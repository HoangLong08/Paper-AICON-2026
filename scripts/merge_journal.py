"""Gộp output các notebook journal (results/j/_raw/<slug>/) thành bảng duy nhất + kiểm tất định.

    python scripts/merge_journal.py            # gộp mọi slug đã tải
    python scripts/merge_journal.py --strict   # exit 1 nếu có job trùng mà sha khác nhau

Sinh (commit được):
  results/j/runs/metrics.csv        một dòng / (cfg_hash, seed) — job FL và tập trung
  results/j/runs/curves.csv.gz      đường cong dạng dài (rid, t_h, acc, f1, version, MB luỹ kế)
  results/j/runs/determinism.csv    job chạy ở >1 notebook: sha, CPU, có trùng không
  results/j/runs/coverage.csv       theo nhóm: số (cell, seed) kỳ vọng / đã có
  results/j/runs/manifests/*.json   run-manifest của từng shard
Giữ local (gitignore): results/j/runs/curves/<rid>.{csv,json}.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "j" / "_raw"
RUNS = ROOT / "results" / "j" / "runs"
PLAN = ROOT / "configs" / "journal" / "_plan.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    (RUNS / "curves").mkdir(parents=True, exist_ok=True)
    (RUNS / "manifests").mkdir(parents=True, exist_ok=True)

    seen: dict[str, list[dict]] = {}
    for slug_dir in sorted(p for p in RAW.iterdir() if p.is_dir()) if RAW.exists() else []:
        src = slug_dir / "results" / "j" / "runs"
        if not src.is_dir():
            print(f"[warn] {slug_dir.name}: không có results/j/runs")
            continue
        if list(src.glob("CANARY_MISMATCH_*.json")):
            print(f"[SKIP] {slug_dir.name}: canary lệch tham chiếu -> không dùng dữ liệu")
            continue
        bad_ref = [js.stem for js in (src / "curves").glob("*.json") if js.stem in plan.get("canary_ref", {})
                   and json.loads(js.read_text(encoding="utf-8"))["curve_sha256"] != plan["canary_ref"][js.stem]]
        if bad_ref:
            print(f"[SKIP] {slug_dir.name}: canary {bad_ref} khác sha tham chiếu -> không dùng dữ liệu")
            continue
        for m in src.glob("run-manifest_*.json"):
            shutil.copy2(m, RUNS / "manifests" / f"{slug_dir.name}__{m.name}")
        for js in sorted((src / "curves").glob("*.json")):
            row = json.loads(js.read_text(encoding="utf-8"))
            row["_slug"] = slug_dir.name
            seen.setdefault(js.stem, []).append(row)
            dst = RUNS / "curves" / js.name
            if not dst.exists():
                shutil.copy2(js, dst)
                shutil.copy2(js.with_suffix(".csv"), dst.with_suffix(".csv"))
    # cả job đã gộp từ trước (local) — đọc lại từ curves/
    for js in sorted((RUNS / "curves").glob("*.json")):
        if js.stem not in seen:
            seen[js.stem] = [json.loads(js.read_text(encoding="utf-8"))]

    det_rows, rows, bad = [], [], 0
    for rid, lst in sorted(seen.items()):
        shas = sorted({r["curve_sha256"] for r in lst})
        if len(lst) > 1:
            det_rows.append({"rid": rid, "tag": lst[0].get("tag"), "n_copies": len(lst), "identical": len(shas) == 1,
                             "slugs": " ".join(r.get("_slug", "?") for r in lst),
                             "cpus": " | ".join(sorted({r.get("fp_cpu", "?") for r in lst})),
                             "acc": " ".join(f"{r.get('acc_final', r.get('test_acc', float('nan'))):.4f}" for r in lst)})
            bad += len(shas) > 1
        rows.append({k: v for k, v in lst[0].items() if k != "_slug"})
    df = pd.DataFrame(rows)
    if len(df):
        df.sort_values("rid").to_csv(RUNS / "metrics.csv", index=False)
    det = pd.DataFrame(det_rows)
    det.to_csv(RUNS / "determinism.csv", index=False)

    # đường cong dạng dài (chỉ FL)
    parts = []
    for rid in sorted(seen):
        c = RUNS / "curves" / f"{rid}.csv"
        if not c.exists():
            continue
        cv = pd.read_csv(c)
        if "t_s" not in cv:
            continue
        parts.append(pd.DataFrame({"rid": rid, "t_h": (cv.t_s / 3600).round().astype(int), "acc": cv.acc.round(6),
                                   "f1": cv.macro_f1.round(6), "version": cv.version,
                                   "mb_down": (cv.bytes_down / 1e6).round(4), "mb_up": (cv.bytes_up / 1e6).round(4)}))
    if parts:
        pd.concat(parts).to_csv(RUNS / "curves.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})

    # độ phủ theo nhóm
    have = set(seen)
    cov = []
    for g, d in plan["groups"].items():
        exp = {f"{c['cfg_hash']}_s{s}" for c in d["cells"] for s in c["seeds"]}
        cov.append({"group": g, "wave": d["wave"], "expected": len(exp), "have": len(exp & have),
                    "pct": round(100 * len(exp & have) / max(len(exp), 1), 1)})
    cov = pd.DataFrame(cov).sort_values(["wave", "group"])
    cov.to_csv(RUNS / "coverage.csv", index=False)

    print(cov.to_string(index=False))
    can = det[det.rid.isin(plan["canary"])] if len(det) else det
    cpus = sorted({r.get("fp_cpu", "?") for lst in seen.values() for r in lst})
    print(f"\n[det ] job có >1 bản: {len(det)}; KHÁC sha: {bad}; canary: {len(can)} dòng, "
          f"identical={bool(len(can)) and bool(can.identical.all())}")
    print(f"[cpu ] {len(cpus)} model CPU: {cpus}")
    if bad:
        print(det[~det.identical].to_string(index=False))
    if args.strict and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
