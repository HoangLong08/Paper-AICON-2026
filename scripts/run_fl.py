"""E2–E6 + journal — mô phỏng FL theo lịch pass (và E1 tập trung), config-driven.

Hai chế độ:

    # hội nghị (giữ nguyên định dạng config cũ: base + grid + seeds)
    python scripts/run_fl.py --config configs/e3_sched.yaml [--shard 0/4] [--synthetic 3000] [--smoke]

    # journal: chạy đúng danh sách job của một shard trong plan (scripts/plan_journal.py)
    python scripts/run_fl.py --plan configs/journal/_plan.json --shard w1s0 [--time-budget-h 11]

Tất định (Amendment 4): `pin_numerics()` ghim MKL/ATen/oneDNN về nhánh AVX2 TRƯỚC
khi import torch; mỗi run chạy trong một process mới (`maxtasksperchild=1`);
mỗi dòng kết quả ghi fingerprint CPU + `curve_sha256` để so canary giữa máy.

Mỗi job → `curves/<rid>.csv` (đường cong) + `curves/<rid>.json` (dòng metrics).
Job đã có đủ hai file thì bỏ qua (resume). Lịch pass: đọc `passes` của từng run;
thiếu file (Kaggle CPU) thì tự chạy E0 với `orbit_config` của run đó.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.determinism import pin_numerics  # noqa: E402

PINNED = pin_numerics()  # TRƯỚC import torch — worker spawn kế thừa os.environ

import argparse  # noqa: E402
import json  # noqa: E402
import multiprocessing as mp  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.data.loader import load_features, split_tensors  # noqa: E402
from src.data.partition import dirichlet, geo_kmeans, partition_summary  # noqa: E402
from src.determinism import configure_torch, curve_sha256, fingerprint  # noqa: E402
from src.fed.central import head_kw, train_central  # noqa: E402
from src.fed.sim import run_simulation  # noqa: E402
from src.fed.train import set_seed  # noqa: E402
from src.manifest import config_hash, load_config, sha256_file, write_manifest  # noqa: E402
from src.models.budget import match  # noqa: E402
from src.models.heads import build_head  # noqa: E402


def ensure_passes(passes: str, orbit_config: str) -> Path:
    p = ROOT / passes
    if not p.exists():
        print(f"[e0 ] {p} chưa có -> chạy scripts/run_orbit.py --config {orbit_config}", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "run_orbit.py"),
                        "--config", orbit_config], check=True, cwd=str(ROOT))
    return p


def make_partition(run: dict, ytr: np.ndarray, sat_names: list[str], seed: int, geo: pd.DataFrame | None,
                   train_paths: np.ndarray | None) -> list[np.ndarray]:
    kind = run["partition"]
    if kind == "dirichlet":
        alpha = float("inf") if str(run["alpha"]) in ("inf", "iid") else float(run["alpha"])
        return dirichlet(ytr, len(sat_names), alpha, seed)
    if kind == "geo":
        if geo is None or train_paths is None:
            raise RuntimeError("partition=geo cần results/features/geo.csv (E0b) — không có thì bỏ ô này")
        g = geo.set_index("path").loc[train_paths]
        return geo_kmeans(g.lat.to_numpy(), g.lon.to_numpy(), len(sat_names), seed)
    raise ValueError(kind)


def load_passes(run: dict) -> tuple[pd.DataFrame, list[str]]:
    """Bảng pass của run, lọc trạm (`gs_subset`), và danh sách vệ tinh dùng làm client."""
    passes = pd.read_csv(ROOT / run["passes"])
    if run.get("gs_subset"):
        passes = passes[passes.gs.isin(list(run["gs_subset"]))].reset_index(drop=True)
    sat_names = sorted(passes.sat.unique())[: int(run["n_clients"])]
    if len(sat_names) < int(run["n_clients"]):
        raise RuntimeError(f"{run['passes']}: chỉ có {len(sat_names)} vệ tinh < n_clients={run['n_clients']}")
    return passes, sat_names


# ----------------------------------------------------------------------------- một job

_FEAT: dict = {}


def _features(path: str | None, synthetic: int):
    key = (path, synthetic)
    if key not in _FEAT:
        feat = load_features(ROOT / path if path else None, synthetic)
        _FEAT[key] = (feat, split_tensors(feat), int(feat["y"].max()) + 1)
    return _FEAT[key]


def run_job(job: dict) -> dict | None:
    """Chạy một job (FL hoặc tập trung) và ghi curves/<rid>.{csv,json}. Gọi trong worker."""
    configure_torch()
    out = Path(job["out"])
    run, seed, rid = job["run"], int(job["seed"]), job["rid"]
    feat, T, n_classes = _features(run.get("features"), job.get("synthetic", 0))
    is_synth = bool(feat["synthetic"])
    fp = fingerprint()
    t0 = time.time()

    if run.get("kind", "fl") == "central":
        res = train_central(run, seed, T, n_classes)
        summ = res["summary"]
        row = {"rid": rid, "tag": job["tag"], "seed": seed, "cfg_hash": job.get("cfg_hash"), **run, **summ}
        print(f"[cen ] {rid}: {run['family']} p={summ['params']} test={summ['test_acc']:.4f}", flush=True)
    else:
        (Xtr, ytr), (Xte, yte) = T["train"], T["test"]
        passes, sat_names = load_passes(run)
        geo = train_paths = None
        if run["partition"] == "geo":
            geo_path = ROOT / "results" / "features" / "geo.csv"
            geo = pd.read_csv(geo_path) if geo_path.exists() else None
            if feat["path"] and geo is not None:
                train_paths = np.load(feat["path"], allow_pickle=False)["path"][feat["split"] == "train"]
        try:
            parts = make_partition(run, ytr.numpy(), sat_names, seed, geo, train_paths)
        except RuntimeError as e:
            print(f"[skip] {rid}: {e}", flush=True)
            return None
        psum = partition_summary(ytr.numpy(), parts, n_classes)
        sats_data = {s: (Xtr[p], ytr[p]) for s, p in zip(sat_names, parts)}
        kw = head_kw(run)
        m = match(run["family"], run["budget"], n_classes=n_classes, **kw)
        set_seed(seed)  # khởi tạo model TẤT ĐỊNH theo seed, độc lập thứ tự/process chạy
        model = build_head(run["family"], 512, n_classes, m["width"], **kw)
        run_cfg = {**run, "rate_up_bps": run["rate_down_bps"] * run["rate_up_ratio"]}
        print(f"[run ] {rid}: {run['algo']} {run['scheduler']}/{run_cfg.get('scheduler_up') or '='} "
              f"{run['family']}{m['params']} {run['partition']}{run.get('alpha', '')} "
              f"down={run['rate_down_bps']/1000:.1f}kbps up×{run['rate_up_ratio']}", flush=True)
        res = run_simulation(passes, sats_data, Xte, yte, model, run_cfg, seed, log=False)
        summ = res["summary"]
        row = {"run_id": job.get("run_id"), "rid": rid, "tag": job["tag"], "seed": seed,
               "cfg_hash": job.get("cfg_hash"), **run_cfg,
               **{f"part_{k}": v for k, v in psum.items()},
               **{k: v for k, v in summ.items() if not k.startswith("level_hist")},
               **{k: json.dumps(v) for k, v in summ.items() if k.startswith("level_hist")}}
    row.update({"n_classes": n_classes, "synthetic": is_synth, "curve_sha256": curve_sha256(res["curve"]),
                "job_wall_s": time.time() - t0, **fp})
    for k in ("gs_subset",):
        if isinstance(row.get(k), (list, tuple)):
            row[k] = "+".join(row[k])
    res["curve"].to_csv(out / "curves" / f"{rid}.csv", index=False)
    (out / "curves" / f"{rid}.json").write_text(json.dumps(row, default=str), encoding="utf-8")
    return row


# ----------------------------------------------------------------------------- dựng job

def jobs_from_config(cfg: dict, smoke: bool, shard: str | None) -> list[dict]:
    """Chế độ hội nghị: rid = <run_id>_<tag>_s<seed> như cũ (run_id theo vị trí)."""
    seeds = cfg["seeds"][:1] if smoke else cfg["seeds"]
    grid = cfg["grid"][:2] if smoke else cfg["grid"]
    shard_i, shard_n = (int(x) for x in shard.split("/")) if shard else (0, 1)
    jobs, run_id = [], -1
    for override in grid:
        for seed in seeds:
            run_id += 1
            if run_id % shard_n != shard_i:
                continue
            run = {"features": cfg["features"], "passes": cfg["passes"], "orbit_config": cfg["orbit_config"],
                   **cfg["base"], **override, **({"days": 1} if smoke else {})}
            run["n_clients"] = cfg["base"]["n_clients"]
            tag = override.get("tag") or "_".join(f"{k}{v}" for k, v in override.items())
            jobs.append({"run_id": run_id, "rid": f"{run_id:04d}_{tag}_s{seed}", "tag": tag, "seed": seed,
                         "run": {k: v for k, v in run.items() if k != "tag"}, "est_s": 600.0,
                         "cfg_hash": config_hash({k: v for k, v in run.items() if k != "tag"})})
    return jobs


def jobs_from_plan(plan: dict, shard: str, smoke: bool) -> list[dict]:
    if shard not in plan["shards"]:
        raise SystemExit(f"shard {shard!r} không có trong plan; có: {sorted(plan['shards'])[:20]}…")
    keys = list(plan.get("canary", [])) + [k for k in plan["shards"][shard]["jobs"] if k not in plan.get("canary", [])]
    if smoke:
        keys = keys[: len(plan.get("canary", [])) + 2]
    jobs = []
    for k in keys:
        pj = plan["jobs"][k]
        run = dict(plan["cfgs"][pj["cfg_hash"]])
        if smoke:
            run.update({"days": 1} if run.get("kind", "fl") == "fl" else {"epochs": 2})
        jobs.append({"key": k, "rid": pj["rid"], "cfg_hash": pj["cfg_hash"], "seed": pj["seed"],
                     "tag": pj["tags"][0], "run": run, "est_s": pj["est_s"]})
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--config")
    g.add_argument("--plan")
    ap.add_argument("--out", default=None)
    ap.add_argument("--synthetic", type=int, default=0)
    ap.add_argument("--smoke", action="store_true", help="1 ngày mô phỏng, ít job")
    ap.add_argument("--shard", default=None, help="config: i/n ; plan: tên shard (vd. w1s0)")
    ap.add_argument("--workers", type=int, default=0, help="số process (0 = os.cpu_count()); mỗi process 1 thread")
    ap.add_argument("--time-budget-h", type=float, default=11.0,
                    help="không nộp job mới nếu ước lượng vượt ngân sách (Kaggle cắt ở 12 h)")
    args = ap.parse_args()

    if args.config:
        cfg = load_config(ROOT / args.config)
        out = Path(args.out) if args.out else ROOT / "results" / cfg["experiment"]
        jobs = jobs_from_config(cfg, args.smoke, args.shard)
        canary: set = set()
        canary_ref: dict = {}
        label = Path(args.config).stem + (f"_shard{args.shard.split('/')[0]}" if args.shard else "")
        experiment, man_cfg = cfg["experiment"], cfg
    else:
        plan_path = ROOT / args.plan
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        out = Path(args.out) if args.out else ROOT / plan["out"]
        jobs = jobs_from_plan(plan, args.shard, args.smoke)
        canary = set(plan.get("canary", []))
        canary_ref = dict(plan.get("canary_ref", {}))
        label = args.shard
        experiment = "journal"
        man_cfg = {"plan": args.plan, "plan_sha256": sha256_file(plan_path), "shard": args.shard,
                   "seeds": sorted({j["seed"] for j in jobs})}
    (out / "curves").mkdir(parents=True, exist_ok=True)

    for pth, oc in sorted({(j["run"]["passes"], j["run"]["orbit_config"]) for j in jobs
                           if j["run"].get("kind", "fl") == "fl"}):
        ensure_passes(pth, oc)

    todo, rows = [], []
    for j in jobs:
        j.update(out=str(out), synthetic=args.synthetic)
        done = out / "curves" / f"{j['rid']}.json"
        if done.exists() and (out / "curves" / f"{j['rid']}.csv").exists():
            rows.append(json.loads(done.read_text(encoding="utf-8")))
            continue
        todo.append(j)
    # Canary trước (so tất định sớm), rồi job dài trước (LPT) để rút ngắn makespan
    todo.sort(key=lambda j: (j.get("key") not in canary, -float(j.get("est_s", 600.0))))
    workers = args.workers or max(1, os.cpu_count() or 1)
    print(f"[pool] {len(todo)} job cần chạy ({len(rows)} đã có), {workers} process, shard {label}, "
          f"pin={PINNED}", flush=True)

    metrics = out / f"metrics_{label}.csv"
    budget_s = args.time_budget_h * 3600.0
    t0 = time.time()
    deferred: list[str] = []
    mismatch: dict = {}
    ctx = mp.get_context("spawn")
    with ctx.Pool(workers, maxtasksperchild=1) as pool:
        pending: list = []
        queue = list(todo)
        while (queue or pending) and not mismatch:
            while queue and len(pending) < workers:
                j = queue.pop(0)
                elapsed = time.time() - t0
                if elapsed + 1.3 * float(j.get("est_s", 600.0)) > budget_s:
                    deferred.append(j["rid"])
                    continue
                pending.append((j, pool.apply_async(run_job, (j,))))
            time.sleep(1.0)
            still = []
            for j, ar in pending:
                if not ar.ready():
                    still.append((j, ar))
                    continue
                try:
                    row = ar.get()
                except Exception as e:  # một job hỏng không được giết cả shard
                    print(f"[FAIL] {j['rid']}: {type(e).__name__}: {e}", flush=True)
                    deferred.append(j["rid"])
                    continue
                if row is None:
                    continue
                ref = canary_ref.get(row["rid"]) if not args.smoke else None
                if ref and row["curve_sha256"] != ref:
                    # máy này không tái tạo nhánh số học tham chiếu -> huỷ shard TRƯỚC khi sinh dữ liệu
                    mismatch = {"rid": row["rid"], "got": row["curve_sha256"], "ref": ref,
                                "fp_cpu": row.get("fp_cpu"), "fingerprint": {k: v for k, v in row.items()
                                                                            if k.startswith("fp_")}}
                    print(f"[ABRT] canary {row['rid']} sha {row['curve_sha256'][:12]} != tham chiếu {ref[:12]} "
                          f"trên {row.get('fp_cpu')} -> huỷ shard", flush=True)
                    pool.terminate()
                    break
                if ref:
                    print(f"[CANY] {row['rid']} khớp tham chiếu trên {row.get('fp_cpu')}", flush=True)
                rows.append(row)
                pd.DataFrame(rows).to_csv(metrics, index=False)
                k = len(rows)
                acc = row.get("acc_final", row.get("test_acc", float("nan")))
                print(f"[done] {k}/{len(jobs)} {row['rid']} acc={acc:.4f} {row.get('wall_s', 0):.0f}s "
                      f"cpu={row.get('fp_cpu', '?')[:40]} sha={row['curve_sha256'][:12]} "
                      f"t={(time.time()-t0)/3600:.2f}h", flush=True)
            pending = still

    if mismatch:
        (out / f"CANARY_MISMATCH_{label}.json").write_text(json.dumps(mismatch, indent=1), encoding="utf-8")
        for rid in [r["rid"] for r in rows] + [mismatch["rid"]]:   # không để lại kết quả nào của máy lệch
            for ext in (".csv", ".json"):
                (out / "curves" / f"{rid}{ext}").unlink(missing_ok=True)
        metrics.unlink(missing_ok=True)
        raise SystemExit(3)
    df = pd.DataFrame(rows)
    df.to_csv(metrics, index=False)
    extra = {"synthetic": bool(args.synthetic), "smoke": args.smoke, "shard": label,
             "n_runs": len(df), "deferred": deferred, "pinned_env": PINNED,
             "torch_threads_per_process": 1, "maxtasksperchild": 1, "workers": workers,
             "cpu_count": os.cpu_count(), "fingerprint": fingerprint(),
             "wall_hours": (time.time() - t0) / 3600}
    if args.config:
        p = ROOT / cfg["passes"]
        extra.update(features_sha256=sha256_file(ROOT / cfg["features"]) if not args.synthetic else None,
                     passes_sha256=sha256_file(p) if p.exists() else None, grid_hash=config_hash(cfg["grid"]))
    else:
        inputs = {j["run"].get("features") for j in jobs} | {j["run"].get("passes") for j in jobs}
        extra.update(inputs_sha256={f: sha256_file(ROOT / f) for f in sorted(x for x in inputs if x)
                                    if (ROOT / f).exists()})
    man = write_manifest(out, experiment, man_cfg, extra=extra)
    man.replace(out / f"run-manifest_{label}.json")
    print(f"[end ] {len(df)} dòng -> {metrics.name}; deferred {len(deferred)}: {deferred[:10]}", flush=True)
    if len(df) and "acc_final" in df:
        cols = [c for c in ("tag",) if c in df]
        print(df.groupby(cols).acc_final.agg(["mean", "std", "count"]).round(4).to_string())


if __name__ == "__main__":
    main()
