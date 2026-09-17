"""EuroSAT RGB (Helber et al., arXiv 1709.00029): index ảnh + split cố định.

Cấu trúc trên Kaggle (`apollo2506/eurosat-dataset`, v6, CC0):
    /kaggle/input/eurosat-dataset/EuroSAT/<Lớp>/<Lớp>_<i>.jpg      (RGB, 27.000 ảnh)
    /kaggle/input/eurosat-dataset/EuroSATallBands/<Lớp>/<Lớp>_<i>.tif  (13 dải, có GeoTIFF tag)

Split: stratified theo lớp, 70/15/15, seed cố định trong config. EuroSAT
KHÔNG có nhóm (patient/scene) công bố → split theo ảnh; tự tương quan không gian
giữa các tile lân cận là hạn chế phải ghi trong Limitations.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CLASSES = [
    "AnnualCrop", "Forest", "HerbaceousVegetation", "Highway", "Industrial",
    "Pasture", "PermanentCrop", "Residential", "River", "SeaLake",
]


def index_images(root: str | Path) -> pd.DataFrame:
    root = Path(root)
    rows = []
    for ci, c in enumerate(CLASSES):
        d = root / c
        if not d.is_dir():
            raise FileNotFoundError(f"thiếu thư mục lớp {d}")
        for p in sorted(d.glob("*.jpg")):
            rows.append({"path": p.relative_to(root).as_posix(), "class_key": c, "y": ci})
    df = pd.DataFrame(rows)
    if len(df) == 0:
        raise RuntimeError(f"không thấy ảnh dưới {root}")
    return df.reset_index(drop=True)


def stratified_split(df: pd.DataFrame, seed: int, frac_val: float = 0.15, frac_test: float = 0.15) -> pd.Series:
    rng = np.random.default_rng(seed)
    split = np.array(["train"] * len(df), dtype=object)
    for _, idx in df.groupby("y").indices.items():
        idx = np.asarray(idx)
        rng.shuffle(idx)
        n_te = int(round(frac_test * len(idx)))
        n_va = int(round(frac_val * len(idx)))
        split[idx[:n_te]] = "test"
        split[idx[n_te : n_te + n_va]] = "val"
    return pd.Series(split, index=df.index, name="split")


def load_cache(path: str | Path) -> dict:
    z = np.load(path, allow_pickle=False)
    return {k: z[k] for k in z.files}
