"""Chặng GPU duy nhất: đặc trưng ResNet18 ImageNet ĐÔNG LẠNH trên EuroSAT RGB
(và RESISC45 cho bản journal — config khoá `dataset`, mặc định eurosat).

    python scripts/run_features.py --config configs/feat.yaml
    python scripts/run_features.py --config configs/feat_resisc45.yaml

Sinh results/features/
    features_resnet18.npz   X[N,512] float32, y, split, path, row_id
    split.csv               path, class_key, y, split
    geo.csv                 (E0b) path, lat, lon nếu GeoTIFF có toạ độ
    run-manifest.json       sha256 của npz, geo_available, thời gian GPU

KHÔNG fine-tune (preregistration §0): fine-tune tập trung rồi mới "liên bang
hoá" head sẽ rò tín hiệu tập trung vào mọi nhánh FL. Cả bài dùng đúng một
cache này; sha256 của nó nằm trong manifest của mọi run phía sau.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data import eurosat, resisc45  # noqa: E402
from src.data.eurosat import stratified_split  # noqa: E402

DATASETS = {"eurosat": eurosat, "resisc45": resisc45}
from src.manifest import load_config, sha256_file, write_manifest  # noqa: E402

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def find_class_root(hint: Path, CLASSES: list[str], max_depth: int = 5) -> Path:
    """Dò thư mục chứa đủ các thư mục lớp của dataset, bắt đầu từ `hint` rồi lên
    /kaggle/input. Điểm mount trên Kaggle có thể lồng thêm một cấp so với cây
    file mà API liệt kê — không đoán, in cây ra log và dò."""
    starts = [hint, hint.parent, Path("/kaggle/input")]
    for s in starts:
        if not s.is_dir():
            continue
        print(f"[data] cây {s}:")
        for p in sorted(s.iterdir())[:20]:
            print(f"        {p.name}{'/' if p.is_dir() else ''}")
        stack = [(s, 0)]
        while stack:
            d, depth = stack.pop()
            if all((d / c).is_dir() for c in CLASSES) and any((d / CLASSES[0]).glob("*.jpg")):
                return d
            if depth < max_depth:
                stack.extend((x, depth + 1) for x in d.iterdir() if x.is_dir() and not x.name.startswith("."))
    raise FileNotFoundError(f"không tìm thấy thư mục chứa {len(CLASSES)} lớp (jpg) quanh {hint}")


class Imgs(Dataset):
    def __init__(self, root: Path, paths: list[str], size: int):
        self.root, self.paths, self.size = root, paths, size

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        im = Image.open(self.root / self.paths[i]).convert("RGB").resize((self.size, self.size), Image.BILINEAR)
        x = (np.asarray(im, dtype=np.float32) / 255.0 - MEAN) / STD
        return torch.from_numpy(x.transpose(2, 0, 1)), i


def geo_probe(bands_root: Path, df: pd.DataFrame) -> pd.DataFrame | None:
    """E0b: đọc tag GeoTIFF (ModelTiepoint + ModelPixelScale + GeoKey) của các
    .tif 13 dải, KHÔNG đọc pixel. Trả về lat/lon tâm tile hoặc None nếu thiếu."""
    try:
        import tifffile
    except ImportError:
        print("[geo ] tifffile không có -> bỏ qua E0b")
        return None
    if not bands_root.is_dir():
        print(f"[geo ] {bands_root} không tồn tại -> bỏ qua E0b")
        return None
    rows, n_fail = [], 0
    t0 = time.time()
    for k, p in enumerate(df.path):
        tif = bands_root / p.replace(".jpg", ".tif")
        try:
            with tifffile.TiffFile(tif) as tf:
                pg = tf.pages[0]
                tags = pg.tags
                tie = tags["ModelTiepointTag"].value
                scale = tags["ModelPixelScaleTag"].value
                x0, y0 = float(tie[3]), float(tie[4])
                sx, sy = float(scale[0]), float(scale[1])
                w, h = pg.imagewidth, pg.imagelength
                cx, cy = x0 + sx * w / 2, y0 - sy * h / 2
                geokeys = tags["GeoKeyDirectoryTag"].value
                epsg = None
                for j in range(4, len(geokeys), 4):
                    if geokeys[j] == 3072:     # ProjectedCSTypeGeoKey
                        epsg = int(geokeys[j + 3])
                        break
                    if geokeys[j] == 2048 and geokeys[j + 3] == 4326:  # GeographicTypeGeoKey
                        epsg = 4326
                rows.append({"path": p, "x": cx, "y": cy, "epsg": epsg})
        except Exception:
            n_fail += 1
        if k % 5000 == 0:
            print(f"[geo ] {k}/{len(df)} ({time.time()-t0:.0f}s, fail {n_fail})", flush=True)
    if not rows:
        print(f"[geo ] không đọc được tag nào (fail {n_fail})")
        return None
    g = pd.DataFrame(rows)
    # UTM (EPSG 326xx) -> lat/lon bằng pyproj nếu có; nếu không, giữ x/y + epsg
    try:
        from pyproj import Transformer
        lat = np.full(len(g), np.nan)
        lon = np.full(len(g), np.nan)
        for epsg, idx in g.groupby("epsg").indices.items():
            if epsg is None or np.isnan(epsg):
                continue
            tr = Transformer.from_crs(f"EPSG:{int(epsg)}", "EPSG:4326", always_xy=True)
            lo, la = tr.transform(g.x.values[idx], g.y.values[idx])
            lat[idx], lon[idx] = la, lo
        g["lat"], g["lon"] = lat, lon
    except ImportError:
        print("[geo ] pyproj không có -> ghi x/y/epsg thô")
    print(f"[geo ] {len(g)} tile có tag, fail {n_fail}, epsg: {g.epsg.value_counts().head(5).to_dict()}")
    return g


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/feat.yaml")
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke: chỉ N ảnh")
    args = ap.parse_args()
    cfg = load_config(ROOT / args.config)
    out = Path(args.out) if args.out else ROOT / "results" / cfg["experiment"]
    out.mkdir(parents=True, exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[env ] device={dev} torch={torch.__version__}")

    ds = DATASETS[cfg.get("dataset", "eurosat")]
    CLASSES = ds.CLASSES
    root = find_class_root(Path(cfg["data_root"]), CLASSES)
    print(f"[data] dataset={cfg.get('dataset', 'eurosat')} root = {root}")
    df = ds.index_images(root)
    if args.limit:
        df = df.sample(n=args.limit, random_state=0).sort_index().reset_index(drop=True)
    df["split"] = stratified_split(df, cfg["split_seed"], cfg["frac_val"], cfg["frac_test"])
    print(f"[data] {len(df)} ảnh, {df.y.nunique()} lớp, split: {df.split.value_counts().to_dict()}")
    df.to_csv(out / "split.csv", index=False)

    import torchvision.models as tvm
    if cfg["backbone"] != "resnet18":
        raise SystemExit("chỉ hỗ trợ resnet18 (prereg §0); đổi = Amendment")
    m = tvm.resnet18(weights=tvm.ResNet18_Weights.IMAGENET1K_V1)
    m.fc = torch.nn.Identity()
    m = m.to(dev).eval().requires_grad_(False)

    dl = DataLoader(Imgs(root, df.path.tolist(), cfg["img_size"]), batch_size=cfg["batch_size"],
                    shuffle=False, num_workers=cfg["num_workers"], pin_memory=(dev == "cuda"))
    X = np.zeros((len(df), 512), dtype=np.float32)
    t0 = time.time()
    with torch.no_grad():
        for b, (xb, ib) in enumerate(dl):
            f = m(xb.to(dev, non_blocking=True)).float().cpu().numpy()
            X[ib.numpy()] = f
            if b % 20 == 0:
                print(f"[feat] batch {b}/{len(dl)} {time.time()-t0:.0f}s", flush=True)
    t_feat = time.time() - t0
    print(f"[feat] xong {X.shape} trong {t_feat:.0f}s; mean={X.mean():.3f} std={X.std():.3f}")

    npz = out / "features_resnet18.npz"
    np.savez_compressed(npz, X=X, y=df.y.to_numpy(np.int64), split=df.split.to_numpy().astype("U5"),
                        path=df.path.to_numpy().astype("U80"), row_id=np.arange(len(df)),
                        classes=np.array(CLASSES, dtype="U40"))
    sha = sha256_file(npz)

    bands_root = root.parent / "EuroSATallBands"  # cùng cấp với thư mục RGB đã dò
    geo = None if (args.limit or cfg.get("dataset", "eurosat") != "eurosat") else geo_probe(bands_root, df)
    geo_available = geo is not None and "lat" in geo and geo.lat.notna().mean() > 0.95
    if geo is not None:
        geo.to_csv(out / "geo.csv", index=False)

    write_manifest(out, cfg["experiment"], cfg, extra={
        "data_root_resolved": str(root), "bands_root_resolved": str(bands_root),
        "features_sha256": sha, "features_bytes": npz.stat().st_size,
        "n_rows": int(len(df)), "feat_dim": 512, "classes": CLASSES,
        "split_counts": df.split.value_counts().to_dict(),
        "feat_seconds": t_feat, "device": dev,
        "geo_available": bool(geo_available),
        "geo_rows": 0 if geo is None else int(len(geo)),
    })
    print(f"[out ] sha256={sha} geo_available={geo_available}")


if __name__ == "__main__":
    main()
