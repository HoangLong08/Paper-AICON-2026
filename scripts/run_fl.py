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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--synthetic", type=int, default=0)
    ap.add_argument("--smoke", action="store_true", help="1 seed, 1 ngày, grid rút gọn")
    ap.add_argument("--shard", default=None, help="i/n: chỉ chạy phần i của lưới (run_id mod n == i)")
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

    rows = []
    run_id = -1
    for gi, override in enumerate(grid):
        run = {**cfg["base"], **override}
        for seed in seeds:
            run_id += 1
            if run_id % shard_n != shard_i:
                continue
            if args.smoke:
                run = {**run, "days": 1}
            tag = override.get("tag") or "_".join(f"{k}{v}" for k, v in override.items())
            rid = f"{run_id:04d}_{tag}_s{seed}"
            if (out / "curves" / f"{rid}.csv").exists() and (out / "curves" / f"{rid}.json").exists():
                rows.append(json.loads((out / "curves" / f"{rid}.json").read_text(encoding="utf-8")))
                print(f"[skip] {rid} đã có", flush=True)
                continue
            try:
                parts = make_partition(run, ytr.numpy(), sat_names, seed, geo, train_paths)
            except RuntimeError as e:
                print(f"[skip] {rid}: {e}", flush=True)
                continue
            psum = partition_summary(ytr.numpy(), parts)
            sats_data = {s: (Xtr[p], ytr[p]) for s, p in zip(sat_names, parts)}
            m = match(run["family"], run["budget"])
            set_seed(seed)  # khởi tạo model TẤT ĐỊNH theo seed, độc lập thứ tự chạy
            model = build_head(run["family"], 512, 10, m["width"])
            run_cfg = {**run, "rate_up_bps": run["rate_down_bps"] * run["rate_up_ratio"]}
            print(f"[run ] {rid}: {run['algo']} {run['scheduler']} {run['family']}{m['params']} "
                  f"{run['partition']}{run.get('alpha','')} down={run['rate_down_bps']/1000:.1f}kbps", flush=True)
            res = run_simulation(passes, sats_data, Xte, yte, model, run_cfg, seed, log=True)
            res["curve"].to_csv(out / "curves" / f"{rid}.csv", index=False)
            row = {"run_id": run_id, "rid": rid, "tag": tag, "seed": seed, **{k: v for k, v in run_cfg.items()},
                   **{f"part_{k}": v for k, v in psum.items()},
                   **{k: v for k, v in res["summary"].items() if k != "level_hist"},
                   "level_hist": json.dumps(res["summary"]["level_hist"]), "synthetic": feat["synthetic"]}
            (out / "curves" / f"{rid}.json").write_text(json.dumps(row, default=str), encoding="utf-8")
            rows.append(row)
            pd.DataFrame(rows).to_csv(out / f"metrics{'' if shard_n == 1 else f'_shard{shard_i}'}.csv", index=False)

    df = pd.DataFrame(rows)
    df.to_csv(out / f"metrics{'' if shard_n == 1 else f'_shard{shard_i}'}.csv", index=False)
    write_manifest(out, cfg["experiment"], cfg, extra={
        "synthetic": feat["synthetic"], "smoke": args.smoke, "shard": args.shard,
        "features_sha256": sha256_file(feat["path"]) if feat["path"] else None,
        "passes_sha256": sha256_file(passes_path),
        "orbit_manifest": json.loads((passes_path.parent / "run-manifest.json").read_text(encoding="utf-8")).get("tle_sha256"),
        "n_runs": len(df), "grid_hash": config_hash(cfg["grid"]),
    })
    if len(df):
        cols = [c for c in ("algo", "scheduler", "family", "budget", "alpha", "rate_down_bps", "duration_noise_s") if c in df]
        print(df.groupby(cols).acc_final.agg(["mean", "std", "count"]).round(4).to_string())


if __name__ == "__main__":
    main()
