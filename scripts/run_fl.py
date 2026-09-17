"""E2–E5 — Mô phỏng FL theo lịch pass, config-driven.

    python scripts/run_fl.py --config configs/e3_sched.yaml [--synthetic 3000] [--smoke]
    python scripts/run_fl.py --config configs/e3_sched.yaml --shard 0/3   # chia lưới cho nhiều notebook

Config: `base` (tham số mặc định) + `grid` (danh sách override, mỗi phần tử là
một cấu hình) + `seeds`. Mỗi (cấu hình, seed) là một run → một dòng trong
metrics.csv + một file curves/<run_id>.csv (accuracy theo thời gian & byte).

Lịch pass: đọc `passes` (results/e0_orbit/passes_planet.csv). Nếu chưa có
(trên Kaggle CPU notebook), tự chạy E0 từ TLE snapshot đã nhúng — cùng config
e0_orbit.yaml nên cùng lịch, cùng sha256 TLE.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.loader import load_features, split_tensors  # noqa: E402
from src.data.partition import dirichlet, geo_kmeans, partition_summary  # noqa: E402
from src.fed.sim import run_simulation  # noqa: E402
from src.fed.train import set_seed  # noqa: E402
from src.manifest import config_hash, load_config, sha256_file, write_manifest  # noqa: E402
from src.models.budget import match  # noqa: E402
from src.models.heads import build_head  # noqa: E402


def ensure_passes(cfg: dict) -> Path:
    p = ROOT / cfg["passes"]
    if not p.exists():
        print(f"[e0 ] {p} chưa có -> chạy scripts/run_orbit.py", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "run_orbit.py"),
                        "--config", cfg["orbit_config"]], check=True, cwd=str(ROOT))
    return p


def make_partition(run: dict, ytr: np.ndarray, sat_names: list[str], seed: int, geo: pd.DataFrame | None,
                   train_paths: np.ndarray | None) -> list[np.ndarray]:
    kind = run["partition"]
    if kind == "dirichlet":
        alpha = float("inf") if run["alpha"] in ("inf", "iid") else float(run["alpha"])
        return dirichlet(ytr, len(sat_names), alpha, seed)
    if kind == "geo":
        if geo is None or train_paths is None:
            raise RuntimeError("partition=geo cần results/features/geo.csv (E0b) — không có thì bỏ ô này")
        g = geo.set_index("path").loc[train_paths]
        return geo_kmeans(g.lat.to_numpy(), g.lon.to_numpy(), len(sat_names), seed)
    raise ValueError(kind)


_W: dict = {}


def _init_worker(passes_path, feat_path, synthetic, sat_names, out, is_synth):
    """Mỗi process nạp dữ liệu MỘT lần; 1 thread torch (đo: nút thắt là tính toán
    từng batch nhỏ, nhiều thread không nhanh hơn — song song theo process)."""
    torch.set_num_threads(1)
    feat = load_features(feat_path, synthetic)
    T = split_tensors(feat)
    geo_path = ROOT / "results" / "features" / "geo.csv"
    geo = pd.read_csv(geo_path) if geo_path.exists() else None
    train_paths = None
    if feat["path"] and geo is not None:
        train_paths = np.load(feat["path"], allow_pickle=False)["path"][feat["split"] == "train"]
    _W.update(passes=pd.read_csv(passes_path), T=T, geo=geo, train_paths=train_paths,
              sat_names=sat_names, out=Path(out), is_synth=is_synth)


def _run_job(job):
    run_id, rid, tag, seed, run = job
    (Xtr, ytr), (Xte, yte) = _W["T"]["train"], _W["T"]["test"]
    try:
        parts = make_partition(run, ytr.numpy(), _W["sat_names"], seed, _W["geo"], _W["train_paths"])
    except RuntimeError as e:
        print(f"[skip] {rid}: {e}", flush=True)
        return None
    psum = partition_summary(ytr.numpy(), parts)
    sats_data = {s: (Xtr[p], ytr[p]) for s, p in zip(_W["sat_names"], parts)}
    m = match(run["family"], run["budget"])
    set_seed(seed)  # khởi tạo model TẤT ĐỊNH theo seed, độc lập thứ tự/process chạy
    model = build_head(run["family"], 512, 10, m["width"])
    run_cfg = {**run, "rate_up_bps": run["rate_down_bps"] * run["rate_up_ratio"]}
    print(f"[run ] {rid}: {run['algo']} {run['scheduler']} {run['family']}{m['params']} "
          f"{run['partition']}{run.get('alpha', '')} down={run['rate_down_bps']/1000:.1f}kbps", flush=True)
    res = run_simulation(_W["passes"], sats_data, Xte, yte, model, run_cfg, seed, log=False)
    out = _W["out"]
    res["curve"].to_csv(out / "curves" / f"{rid}.csv", index=False)
    row = {"run_id": run_id, "rid": rid, "tag": tag, "seed": seed, **run_cfg,
           **{f"part_{k}": v for k, v in psum.items()},
           **{k: v for k, v in res["summary"].items() if k != "level_hist"},
           "level_hist": json.dumps(res["summary"]["level_hist"]), "synthetic": _W["is_synth"]}
    (out / "curves" / f"{rid}.json").write_text(json.dumps(row, default=str), encoding="utf-8")
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--synthetic", type=int, default=0)
    ap.add_argument("--smoke", action="store_true", help="1 seed, 1 ngày, grid rút gọn")
    ap.add_argument("--shard", default=None, help="i/n: chỉ chạy phần i của lưới (run_id mod n == i)")
    ap.add_argument("--workers", type=int, default=0, help="số process (0 = os.cpu_count()); mỗi process 1 thread torch")
    args = ap.parse_args()
    cfg = load_config(ROOT / args.config)
    out = Path(args.out) if args.out else ROOT / "results" / cfg["experiment"]
    (out / "curves").mkdir(parents=True, exist_ok=True)

    passes_path = ensure_passes(cfg)
    passes = pd.read_csv(passes_path)
    sat_names = sorted(passes.sat.unique())[: cfg["base"]["n_clients"]]
    feat = load_features(ROOT / cfg["features"], args.synthetic)
    T = split_tensors(feat)
    (Xtr, ytr), (Xte, yte) = T["train"], T["test"]
    tr_mask = feat["split"] == "train"
    geo_path = ROOT / "results" / "features" / "geo.csv"
    geo = pd.read_csv(geo_path) if geo_path.exists() else None
    train_paths = None
    if feat["path"] and geo is not None:
        z = np.load(feat["path"], allow_pickle=False)
        train_paths = z["path"][tr_mask]

    seeds = cfg["seeds"][:1] if args.smoke else cfg["seeds"]
    grid = cfg["grid"][:2] if args.smoke else cfg["grid"]
    print(f"[data] train {len(Xtr)} test {len(Xte)} clients {len(sat_names)} synthetic={feat['synthetic']} "
          f"grid {len(grid)} x seeds {len(seeds)}")

    shard_i, shard_n = (0, 1)
    if args.shard:
        shard_i, shard_n = (int(x) for x in args.shard.split("/"))

    jobs, rows = [], []
    run_id = -1
    for override in grid:
        for seed in seeds:
            run_id += 1
            if run_id % shard_n != shard_i:
                continue
            run = {**cfg["base"], **override, **({"days": 1} if args.smoke else {})}
            tag = override.get("tag") or "_".join(f"{k}{v}" for k, v in override.items())
            rid = f"{run_id:04d}_{tag}_s{seed}"
            done = out / "curves" / f"{rid}.json"
            if done.exists() and (out / "curves" / f"{rid}.csv").exists():
                rows.append(json.loads(done.read_text(encoding="utf-8")))
                print(f"[skip] {rid} đã có", flush=True)
                continue
            jobs.append((run_id, rid, tag, seed, run))

    workers = args.workers or max(1, os.cpu_count() or 1)
    print(f"[pool] {len(jobs)} run cần chạy, {workers} process, shard {shard_i}/{shard_n}", flush=True)
    ctx_args = (str(passes_path), str(ROOT / cfg["features"]) if not args.synthetic else None, args.synthetic,
                sat_names, str(out), bool(feat["synthetic"]))
    metrics_name = f"metrics{'' if shard_n == 1 else f'_shard{shard_i}'}.csv"
    t0 = time.time()
    if workers == 1:
        _init_worker(*ctx_args)
        it = map(_run_job, jobs)
    else:
        pool = mp.get_context("spawn").Pool(workers, initializer=_init_worker, initargs=ctx_args)
        it = pool.imap_unordered(_run_job, jobs)
    for k, row in enumerate(it, 1):
        if row is None:
            continue
        rows.append(row)
        pd.DataFrame(rows).to_csv(out / metrics_name, index=False)
        eta = (time.time() - t0) / k * (len(jobs) - k)
        print(f"[done] {k}/{len(jobs)} {row['rid']} acc@7d={row['acc_final']:.4f} {row['wall_s']:.0f}s  ETA {eta/60:.0f} phút", flush=True)
    if workers > 1:
        pool.close(); pool.join()

    df = pd.DataFrame(rows)
    df.to_csv(out / f"metrics{'' if shard_n == 1 else f'_shard{shard_i}'}.csv", index=False)
    write_manifest(out, cfg["experiment"], cfg, extra={
        "synthetic": feat["synthetic"], "smoke": args.smoke, "shard": args.shard,
        "features_sha256": sha256_file(feat["path"]) if feat["path"] else None,
        "passes_sha256": sha256_file(passes_path),
        "orbit_manifest": json.loads((passes_path.parent / "run-manifest.json").read_text(encoding="utf-8")).get("tle_sha256"),
        "n_runs": len(df), "grid_hash": config_hash(cfg["grid"]),
        # 1 thread/process: kết quả tất định, độc lập số process; số thread KHÁC làm lệch số
        "torch_threads_per_process": 1, "workers": workers, "cpu_count": os.cpu_count(),
    })
    if len(df):
        cols = [c for c in ("algo", "scheduler", "family", "budget", "alpha", "rate_down_bps", "duration_noise_s") if c in df]
        print(df.groupby(cols).acc_final.agg(["mean", "std", "count"]).round(4).to_string())


if __name__ == "__main__":
    main()
