"""Lập plan chạy cho bản journal (preregistration Amendment 4).

    python scripts/plan_journal.py                       # configs/journal/*.yaml -> configs/journal/_plan.json
    python scripts/plan_journal.py --missing results/j/runs --waves 1   # thêm shard bù cho job thiếu
    python scripts/plan_journal.py --summary             # in bảng cell/job/chi phí, không ghi

Mỗi `configs/journal/<x>.yaml`:
    group: E3            # tên nhóm phân tích
    wave: 1              # wave Kaggle (job dùng chung nhiều nhóm vào wave SỚM nhất)
    seeds: [0, ..., 15]  # mặc định 0–15
    base: {...}          # ghi đè DEFAULTS cho cả file
    replicate: 3         # (chỉ W0) mọi job của file vào ĐỦ 3 shard, để so tất định
    cells:
      - {tag: wa_r2400, arm: wa, rate_down_bps: 2400}      # một cell
      - product: {arm: [wa, q8], rate_down_bps: [1200, 2400]}   # tích Đề-các, tag tự sinh

`arm` là bí danh (bảng ARMS) cho scheduler/ladder. Mỗi cell resolve ra một cấu
hình đầy đủ (DEFAULTS ← base ← cell); `cfg_hash` tính trên DẠNG CHUẨN (bỏ khoá
không ảnh hưởng số học, vd. ladder của scheduler cố định) ⇒ cùng cấu hình ở E3,
E4, E5, E6 chỉ chạy một lần (harness tất định nên dùng chung là hợp lệ).

Chia shard: LPT theo chi phí ước lượng (bảng FAM_COST đo từ wall_s hội nghị),
mỗi shard 4 process, makespan ≤ --target-h (mặc định 10 h; run_fl dừng nộp
job ở 11,3 h, Kaggle cắt ở 12 h). Job chưa chạy kịp -> `--missing` sinh shard bù.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import heapq
import itertools
import json
import math
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PLAN = ROOT / "configs" / "journal" / "_plan.json"
FEAT_EUROSAT = "results/features/features_resnet18.npz"
FEAT_RESISC = "results/features_resisc45/features_resnet18.npz"

DEFAULTS_FL = {
    "kind": "fl",
    "features": FEAT_EUROSAT,
    "passes": "results/e0_orbit/passes_planet.csv",
    "orbit_config": "configs/e0_orbit.yaml",
    "gs_subset": None,
    "n_clients": 20,
    "days": 7,
    "eval_every_s": 3600,
    "family": "qikan",
    "budget": 19500,
    "n_freq": None,
    "algo": "fedbuff",
    "buffer_k": 4,
    "server_lr": 1.0,
    "staleness_weight": "sqrt",
    "sync_min_frac": 0.8,
    "prox_mu": 0.0,
    "local_epochs": 2,
    "lr": 0.001,
    "weight_decay": 0.0,
    "batch_size": 64,
    "partition": "dirichlet",
    "alpha": 0.5,
    "rate_down_bps": 2400,
    "rate_up_ratio": 0.25,
    "overhead_s": 10.0,
    "duration_noise_s": 0.0,
    "scheduler": "window_aware",
    "ladder": "prereg",
    "margin": 0.0,
    "scheduler_up": None,
    "ladder_up": None,
    "ef": "both",
}
DEFAULTS_CENTRAL = {
    "kind": "central",
    "features": FEAT_EUROSAT,
    "family": "qikan",
    "budget": 19500,
    "n_freq": None,
    "epochs": 30,
    "lr": 0.001,
    "weight_decay": 0.0,
    "batch_size": 128,
}

ARMS = {
    "wa": {"scheduler": "window_aware", "ladder": "prereg"},
    "wa_ext": {"scheduler": "window_aware", "ladder": "ext"},
    "wa_dense": {"scheduler": "window_aware", "ladder": "dense"},
    "wa_skip8": {"scheduler": "window_aware", "ladder": "skip_q8"},
    "wa_skip4": {"scheduler": "window_aware", "ladder": "skip_q4"},
    "oracle": {"scheduler": "oracle", "ladder": "prereg"},
    "perm": {"scheduler": "permuted", "ladder": "prereg"},
    "perm_ext": {"scheduler": "permuted", "ladder": "ext"},
    "perm_dense": {"scheduler": "permuted", "ladder": "dense"},
    "none": {"scheduler": "none_drop"},
    "q8": {"scheduler": "fixed_q8"},
    "q4": {"scheduler": "fixed_q4"},
    "q2": {"scheduler": "fixed_q2"},
    "tk20": {"scheduler": "fixed_topk20_q8"},
    "tk10": {"scheduler": "fixed_topk10_q4"},
    "tk5": {"scheduler": "fixed_topk5_q4"},
    "tk2": {"scheduler": "fixed_topk2_q4"},
}
ADAPTIVE = {"window_aware", "oracle", "permuted"}

# Chi phí (giây, 1 thread, Kaggle CPU, 7 ngày) = overhead + activity × train,
# đo từ wall_s hội nghị (results/e*/metrics*.csv): qikan none 40 / wa 610;
# kan none 285 / wa 1830–1955; mlp none 4 / wa 160–230; linear none 77 / wa 98.
FAM_COST = {  # (overhead_s, train_s)
    ("qikan", 19500): (45, 620), ("qikan", 25000): (50, 680), ("qikan", 80000): (45, 700),
    ("mlp", 19500): (8, 170), ("mlp", 25000): (8, 190), ("mlp", 80000): (8, 240),
    ("linear", 0): (80, 30),
    ("kan", 19500): (290, 1600), ("kan", 25000): (300, 1700), ("kan", 80000): (300, 1750),
}
CENTRAL_SEC_PER_EPOCH = {"linear": 0.17, "mlp": 0.25, "kan": 2.2, "qikan": 0.8}
MEDIAN_PASS_S = 360.0   # results/e0_orbit/pass_stats.csv (Planet, 4 trạm)
STARTUP_S = 10.0        # spawn + nạp đặc trưng mỗi job


# ----------------------------------------------------------------------------- resolve

def short(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).replace(".", "p").replace("/", "-")


ABBR = {"rate_down_bps": "r", "rate_up_ratio": "u", "alpha": "a", "budget": "b", "buffer_k": "K",
        "duration_noise_s": "n", "margin": "m", "days": "d", "lr": "lr", "n_freq": "nf", "algo": "",
        "family": "", "arm": "", "partition": "", "ef": "ef", "staleness_weight": "sw", "gs_subset": "gs",
        "passes": "P", "features": "F", "scheduler_up": "up", "ladder_up": "lu"}


def auto_tag(params: dict) -> str:
    parts = []
    for k, v in params.items():
        if k == "features":
            v = "resisc" if "resisc" in str(v) else "eurosat"
        elif k == "passes":
            v = Path(str(v)).stem.replace("passes_", "") + ("14d" if "14d" in str(v) else "")
        elif isinstance(v, (list, tuple)):
            v = "+".join(map(str, v))
        parts.append(f"{ABBR.get(k, k)}{short(v)}")
    return "_".join(parts)


def expand_cells(cells: list[dict]) -> list[tuple[str, dict]]:
    out = []
    for c in cells:
        if "product" in c:
            keys = list(c["product"])
            fixed = {k: v for k, v in c.items() if k not in ("product", "tag_prefix")}
            for combo in itertools.product(*(c["product"][k] for k in keys)):
                params = dict(zip(keys, combo))
                tag = (c.get("tag_prefix", "") + auto_tag(params))
                out.append((tag, {**fixed, **params}))
        else:
            params = {k: v for k, v in c.items() if k != "tag"}
            out.append((c.get("tag") or auto_tag(params), params))
    return out


def resolve(base: dict, params: dict) -> dict:
    kind = params.get("kind", base.get("kind", "fl"))
    run = copy.deepcopy(DEFAULTS_CENTRAL if kind == "central" else DEFAULTS_FL)
    for src in (base, params):
        for k, v in src.items():
            if k == "arm":
                run.update(ARMS[v])
            elif k == "arm_up":
                a = ARMS[v]
                run["scheduler_up"] = a["scheduler"]
                run["ladder_up"] = a.get("ladder")
            else:
                run[k] = v
    unknown = set(run) - set(DEFAULTS_CENTRAL if kind == "central" else DEFAULTS_FL)
    if unknown:
        raise SystemExit(f"khoá lạ {sorted(unknown)} trong cell {params}")
    if run.get("gs_subset"):
        run["gs_subset"] = sorted(run["gs_subset"])
    return run


def canonical(run: dict) -> dict:
    """Dạng chuẩn để băm: bỏ/chuẩn hoá khoá không ảnh hưởng số học."""
    c = dict(run)
    if c["kind"] == "central":
        if c["family"] == "qikan":
            c["n_freq"] = c["n_freq"] or 3
        else:
            c["n_freq"] = None
        if c["family"] == "linear":
            c["budget"] = 0
        return c
    if c["family"] == "qikan":
        c["n_freq"] = c["n_freq"] or 3
    else:
        c["n_freq"] = None
    if c["family"] == "linear":
        c["budget"] = 0
    down, up = c["scheduler"], c["scheduler_up"] or c["scheduler"]
    lad_down = c["ladder"] if down in ADAPTIVE else None
    lad_up = (c["ladder_up"] or c["ladder"]) if up in ADAPTIVE else None
    m_down = float(c["margin"] or 0.0) if down == "window_aware" else 0.0
    m_up = float(c["margin"] or 0.0) if up == "window_aware" else 0.0
    c.update(scheduler=down, scheduler_up=up, ladder=lad_down, ladder_up=lad_up, margin=(m_down, m_up))
    if c["algo"] == "fedbuff":
        c["sync_min_frac"] = None
    else:
        c.update(buffer_k=None, server_lr=None, staleness_weight=None)
    if c["partition"] != "dirichlet":
        c["alpha"] = None
    else:
        c["alpha"] = "inf" if str(c["alpha"]) in ("inf", "iid") else float(c["alpha"])
    for k in ("rate_down_bps", "rate_up_ratio", "overhead_s", "duration_noise_s", "lr", "server_lr", "days"):
        if c.get(k) is not None:
            c[k] = float(c[k])
    return c


def cfg_hash(run: dict) -> str:
    blob = json.dumps(canonical(run), sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def fp32_bytes_est(run: dict) -> int:
    from src.models.budget import match
    from src.models.heads import params_for_width

    n_classes = 45 if "resisc" in run["features"] else 10
    kw = {"n_freq": run["n_freq"]} if run["family"] == "qikan" and run.get("n_freq") else {}
    m = match(run["family"], run["budget"], n_classes=n_classes, **kw)
    return 4 * params_for_width(run["family"], 512, n_classes, m["width"], **kw) + 12


def est_cost(run: dict) -> float:
    if run["kind"] == "central":
        f = 1.3 if "resisc" in run["features"] else 1.0
        return STARTUP_S + run["epochs"] * CENTRAL_SEC_PER_EPOCH[run["family"]] * f * 1.3
    fam = run["family"]
    b = 0 if fam == "linear" else min((bb for (ff, bb) in FAM_COST if ff == fam), key=lambda x: abs(x - run["budget"]))
    over, train = FAM_COST[(fam, b)]
    act = 1.0
    if run["scheduler"] == "none_drop" and (run["scheduler_up"] in (None, "none_drop")):
        cap_up = run["rate_down_bps"] * run["rate_up_ratio"] * (MEDIAN_PASS_S - run["overhead_s"]) / 8
        act = 1.0 if fp32_bytes_est(run) <= cap_up else 0.0
    f = (run["days"] / 7.0) * (run["local_epochs"] / 2.0) * (1.25 if "resisc" in run["features"] else 1.0)
    return (STARTUP_S + (over + act * train) * f * 1.15) * calib(run)


def calib(run: dict) -> float:
    """Hiệu chỉnh theo wall_s THẬT của wave 1 (01/12/2026, 892 job FL, Kaggle Intel 4 process):
    trung vị thực/ước lượng = 1,09 nhưng lệch theo nhóm — QI-KAN 19,5k mức cố định ≈1,20,
    window-aware ≈1,08, permuted ≈0,90; head 80k (QI-KAN, MLP) ≈1,50; KAN 80k ≈1,20;
    FedAvg/FedProx ≈0,62 (vòng đồng bộ bỏ update cũ ⇒ ít lần train)."""
    fam, sch = run["family"], run["scheduler"]
    c = 1.0
    if fam in ("qikan", "mlp") and run["budget"] >= 80000:
        c = 1.5
    elif fam == "kan":
        c = 1.2 if run["budget"] >= 80000 else 1.1
    elif fam == "qikan":
        c = 1.2 if sch.startswith("fixed_") else (0.9 if sch == "permuted" else 1.08)
    if run["algo"] in ("fedavg", "fedprox"):
        c *= 0.62
    return c


# ----------------------------------------------------------------------------- shard

def makespan(costs: list[float], workers: int) -> float:
    h = [0.0] * workers
    for c in sorted(costs, reverse=True):
        t = heapq.heappop(h)
        heapq.heappush(h, t + c)
    return max(h)


def pack(keys: list[str], cost: dict[str, float], workers: int, target_s: float, prefix: str) -> dict:
    if not keys:
        return {}
    total = sum(cost[k] for k in keys)
    n = max(1, math.ceil(total / (workers * target_s)))
    while True:
        bins = [(0.0, i, []) for i in range(n)]
        heapq.heapify(bins)
        for k in sorted(keys, key=lambda k: -cost[k]):
            load, i, lst = heapq.heappop(bins)
            lst.append(k)
            heapq.heappush(bins, (load + cost[k], i, lst))
        shards = {f"{prefix}s{i}": lst for _, i, lst in sorted(bins, key=lambda b: b[1])}
        spans = {s: makespan([cost[k] for k in lst], workers) for s, lst in shards.items()}
        if max(spans.values()) <= target_s or n > 200:
            return {s: {"jobs": lst, "est_core_h": round(sum(cost[k] for k in lst) / 3600, 2),
                        "est_makespan_h": round(spans[s] / 3600, 2)} for s, lst in shards.items()}
        n += 1


# ----------------------------------------------------------------------------- main

def build(cfg_dir: Path, workers: int, target_h: float) -> dict:
    cfgs, jobs, groups = {}, {}, {}
    replicate: dict[int, list[str]] = {}
    for f in sorted(cfg_dir.glob("*.yaml")):
        y = yaml.safe_load(f.read_text(encoding="utf-8"))
        grp, wave = y["group"], int(y["wave"])
        seeds = y.get("seeds", list(range(16)))
        base = y.get("base", {})
        cells = []
        for tag, params in expand_cells(y["cells"]):
            run = resolve(base, params)
            h = cfg_hash(run)
            cfgs.setdefault(h, run)
            cells.append({"tag": tag, "cfg_hash": h, "params": params, "seeds": seeds})
            for s in seeds:
                rid = f"{h}_s{s}"
                j = jobs.setdefault(rid, {"rid": rid, "cfg_hash": h, "seed": s, "tags": [], "groups": [],
                                          "wave": wave, "est_s": round(est_cost(run), 1)})
                j["wave"] = min(j["wave"], wave)
                if tag not in j["tags"]:
                    j["tags"].append(tag)
                if grp not in j["groups"]:
                    j["groups"].append(grp)
                if y.get("replicate"):
                    replicate.setdefault(int(y["replicate"]), []).append(rid)
        tags = [c["tag"] for c in cells]
        dup = {t for t in tags if tags.count(t) > 1}
        if dup:
            raise SystemExit(f"{f.name}: tag trùng {sorted(dup)}")
        if grp in groups:
            raise SystemExit(f"group {grp} khai báo hai lần")
        groups[grp] = {"wave": wave, "file": f.name, "cells": cells, "note": y.get("note", "")}

    # canary: 2 job 1 ngày, chạy ở MỌI shard -> so sha giữa máy suốt chiến dịch
    canary = []
    for tag, arm, seed in (("canary_wa_1d", "wa", 1), ("canary_tk5_1d", "tk5", 5)):
        run = resolve({}, {"arm": arm, "days": 1})
        h = cfg_hash(run)
        cfgs.setdefault(h, run)
        rid = f"{h}_s{seed}"
        jobs.setdefault(rid, {"rid": rid, "cfg_hash": h, "seed": seed, "tags": [tag], "groups": ["canary"],
                              "wave": 0, "est_s": round(est_cost(run), 1)})
        canary.append(rid)

    shards = {}
    rep_keys = set()
    for k, keys in replicate.items():
        rep_keys |= set(keys)
        for i in range(k):
            shards[f"w0s{i}"] = {"jobs": keys, "est_core_h": round(sum(jobs[r]["est_s"] for r in keys) / 3600, 2),
                                 "est_makespan_h": round(makespan([jobs[r]["est_s"] for r in keys], workers) / 3600, 2)}
    cost = {r: j["est_s"] for r, j in jobs.items()}
    for w in sorted({j["wave"] for j in jobs.values()}):
        keys = [r for r, j in jobs.items() if j["wave"] == w and r not in canary and r not in rep_keys]
        shards.update(pack(keys, cost, workers, target_h * 3600, f"w{w}"))
    ref_file = cfg_dir / "canary_ref.json"   # sha tham chiếu đo ở cổng W0 (nấc đã chốt)
    canary_ref = json.loads(ref_file.read_text(encoding="utf-8")) if ref_file.exists() else {}
    return {"version": 1, "created": date.today().isoformat(), "out": "results/j/runs",
            "workers": workers, "target_h": target_h, "canary": canary, "canary_ref": canary_ref,
            "cfgs": cfgs, "jobs": jobs, "groups": groups, "shards": shards}


def summary(plan: dict) -> None:
    print(f"{'group':12s} {'wave':>4s} {'cells':>5s} {'jobs':>5s} {'mới':>5s}")
    seen = set()
    for g, d in sorted(plan["groups"].items(), key=lambda kv: (kv[1]["wave"], kv[0])):
        rids = {f"{c['cfg_hash']}_s{s}" for c in d["cells"] for s in c["seeds"]}
        new = rids - seen
        seen |= rids
        print(f"{g:12s} {d['wave']:>4d} {len(d['cells']):>5d} {len(rids):>5d} {len(new):>5d}")
    print(f"\nunique cfgs {len(plan['cfgs'])}, unique jobs {len(plan['jobs'])}")
    by_w: dict = {}
    for s, d in plan["shards"].items():
        w = s.split("s")[0]
        by_w.setdefault(w, []).append(d)
    for w, ds in sorted(by_w.items()):
        print(f"wave {w}: {len(ds)} shard, {sum(d['est_core_h'] for d in ds):.0f} core-h, "
              f"makespan max {max(d['est_makespan_h'] for d in ds):.1f} h, "
              f"jobs {sum(len(d['jobs']) for d in ds)}")


def add_missing(plan: dict, runs_dir: Path, waves: list[int], workers: int, target_h: float,
                exclude_shards: list[str] | None = None) -> list[str]:
    """Shard bù cho job chưa có kết quả. `exclude_shards`: shard đang chạy — job của chúng
    không đưa vào shard bù (tránh chạy trùng). Chi phí tính lại bằng est_cost đã hiệu chỉnh."""
    have = {p.stem for p in (runs_dir / "curves").glob("*.json")} if (runs_dir / "curves").exists() else set()
    busy = {r for s in (exclude_shards or []) for r in plan["shards"][s]["jobs"]}
    miss = [r for r, j in plan["jobs"].items() if j["wave"] in waves and r not in have
            and r not in plan["canary"] and r not in busy]
    for r in miss:
        plan["jobs"][r]["est_s"] = round(est_cost(plan["cfgs"][plan["jobs"][r]["cfg_hash"]]), 1)
    n = 1 + max([int(s[1:].split("s")[0]) for s in plan["shards"] if s.startswith("m")] or [0])
    new = pack(miss, {r: plan["jobs"][r]["est_s"] for r in miss}, workers, target_h * 3600, f"m{n}")
    plan["shards"].update(new)
    print(f"[miss] {len(miss)} job thiếu ở wave {waves} -> {len(new)} shard bù: {sorted(new)}")
    return sorted(new)


def extend(plan: dict, cfg_dir: Path, files: list[str], workers: int, target_h: float) -> list[str]:
    """Nối nhóm MỚI (file yaml) vào plan đã chạy mà KHÔNG đóng gói lại shard cũ.

    cfg/job đã có (trùng cfg_hash) được dùng lại; chỉ job chưa có trong plan được
    đóng gói vào shard `w<wave>s*` mới. Dùng cho wave hiệu chỉnh (Amendment 5)."""
    new_jobs: list[str] = []
    for name in files:
        f = cfg_dir / name
        y = yaml.safe_load(f.read_text(encoding="utf-8"))
        grp, wave = y["group"], int(y["wave"])
        if grp in plan["groups"]:
            raise SystemExit(f"group {grp} đã có trong plan")
        seeds = y.get("seeds", list(range(16)))
        base = y.get("base", {})
        cells = []
        for tag, params in expand_cells(y["cells"]):
            run = resolve(base, params)
            h = cfg_hash(run)
            plan["cfgs"].setdefault(h, run)
            cells.append({"tag": tag, "cfg_hash": h, "params": params, "seeds": seeds})
            for s in seeds:
                rid = f"{h}_s{s}"
                if rid not in plan["jobs"]:
                    plan["jobs"][rid] = {"rid": rid, "cfg_hash": h, "seed": s, "tags": [], "groups": [],
                                         "wave": wave, "est_s": round(est_cost(run), 1)}
                    new_jobs.append(rid)
                j = plan["jobs"][rid]
                if tag not in j["tags"]:
                    j["tags"].append(tag)
                if grp not in j["groups"]:
                    j["groups"].append(grp)
        tags = [c["tag"] for c in cells]
        dup = {t for t in tags if tags.count(t) > 1}
        if dup:
            raise SystemExit(f"{f.name}: tag trùng {sorted(dup)}")
        plan["groups"][grp] = {"wave": wave, "file": f.name, "cells": cells, "note": y.get("note", "")}
    by_wave: dict[int, list[str]] = {}
    for r in new_jobs:
        by_wave.setdefault(plan["jobs"][r]["wave"], []).append(r)
    made = []
    for w, keys in sorted(by_wave.items()):
        if any(s.startswith(f"w{w}s") for s in plan["shards"]):
            raise SystemExit(f"wave {w} đã có shard; dùng số wave mới")
        new = pack(keys, {r: plan["jobs"][r]["est_s"] for r in keys}, workers, target_h * 3600, f"w{w}")
        plan["shards"].update(new)
        made += sorted(new)
    print(f"[ext ] {len(new_jobs)} job mới -> shard {made}")
    return made


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg-dir", default="configs/journal")
    ap.add_argument("--extend", default="", help="nối nhóm mới vào plan hiện có, vd. f1_efcorr.yaml,f2_efcorr.yaml")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--target-h", type=float, default=10.0)
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--missing", default=None)
    ap.add_argument("--waves", default="1", help="danh sách wave cho --missing, vd. 1,2")
    ap.add_argument("--exclude-shards", default="", help="shard đang chạy, vd. w1s5,w2s0")
    args = ap.parse_args()
    if args.extend:
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        extend(plan, ROOT / args.cfg_dir, [f for f in args.extend.split(",") if f], args.workers, args.target_h)
    elif args.missing:
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        add_missing(plan, ROOT / args.missing, [int(w) for w in args.waves.split(",")], args.workers, args.target_h,
                    [s for s in args.exclude_shards.split(",") if s])
    else:
        plan = build(ROOT / args.cfg_dir, args.workers, args.target_h)
    summary(plan)
    if not args.summary:
        PLAN.write_text(json.dumps(plan, indent=1, sort_keys=False, default=str) + "\n", encoding="utf-8")
        print(f"-> {PLAN.relative_to(ROOT)}  ({PLAN.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
