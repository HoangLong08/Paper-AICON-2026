"""Thống kê theo preregistration: Wilcoxon ghép cặp theo seed + Holm theo family,
rank-biserial, bootstrap CI, sàn nhiễu seed.

    python scripts/run_stats.py

Đọc results/e{1..5}_*/metrics*.csv (gộp shard), ghi results/stats/
    e1_summary.csv          mean ± std accuracy × (family, budget)
    e1_h2.json              non-inferiority QI-KAN vs MLP/KAN tại 19,5k (H2)
    e3_h1.json              family "window_aware vs {oracle, permuted, none_drop, fixed_*}" tại
                            rate quyết định 2400 (H1a, H1b), Holm; + theo từng rate
    e3_summary.csv          mean ± std acc_final/acc_3d/acc_auc/bytes × (scheduler, rate)
    e4_h4.json              dấu của Δ(wa − ftk20), Δ(wa − none) theo alpha (H4)
    e5_floor.json           sàn nhiễu 8 seed cấu hình mặc định (H3)
    e5_family.csv           head × scheduler trong FL (E5c)
    e2_summary.csv
    run-manifest.json
Mọi p-value đi kèm p_min_achievable; n < 8 ở cặp quyết định -> ghi cảnh báo.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.eval.stats import bootstrap_ci, friedman, holm, paired_test  # noqa: E402
from src.manifest import write_manifest  # noqa: E402

import os  # noqa: E402

RES = Path(os.environ.get("P5_RESULTS", ROOT / "results"))  # P5_RESULTS: chỉ để smoke-test trên results/_smoke*
OUT = RES / "stats"
DECISIVE_RATE = 2400


def load_exp(name: str) -> pd.DataFrame | None:
    d = RES / name
    files = sorted(d.glob("metrics*.csv")) if d.exists() else []
    if not files:
        print(f"[skip] {name}: chưa có metrics")
        return None
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    if "rid" in df:
        df = df.drop_duplicates("rid")
    if "synthetic" in df and df.synthetic.any():
        print(f"[WARN] {name}: có run synthetic -> mọi số là PLACEHOLDER")
    return df


def last24h_mean(exp: str) -> pd.DataFrame:
    """THĂM DÒ (Amendment 3.4): trung bình accuracy trên 24 h mô phỏng cuối.
    Tính lại từ curves đã có — endpoint một thời điểm dao động mạnh."""
    rows = []
    for js in sorted((RES / exp / "curves").glob("*.json")):
        c = pd.read_csv(js.with_suffix(".csv"))
        tmax = c.t_s.max()
        rows.append({"rid": json.loads(js.read_text(encoding="utf-8"))["rid"],
                     "acc_last24h": float(c[c.t_s >= tmax - 86400].acc.mean()),
                     "acc_peak": float(c.acc.max()),
                     "acc_drop_from_peak": float(c.acc.max() - c.acc.iloc[-1])})
    return pd.DataFrame(rows)


def paired_family(df: pd.DataFrame, key: str, ref: str, others: list[str], metric: str) -> dict:
    """Ghép cặp theo seed giữa ref và từng đối thủ; Holm trên cả family."""
    piv = df.pivot_table(index="seed", columns=key, values=metric)
    out, praw = {}, {}
    for o in others:
        if o not in piv or ref not in piv:
            continue
        both = piv[[ref, o]].dropna()
        t = paired_test(both[ref].to_numpy(), both[o].to_numpy())
        lo, hi = bootstrap_ci(np.array([np.mean(np.random.default_rng(i).choice(both[ref] - both[o], len(both)))
                                        for i in range(2000)]))
        t["ci95_mean_diff"] = [lo, hi]
        t["ref_mean"], t["other_mean"] = float(both[ref].mean()), float(both[o].mean())
        out[o] = t
        praw[o] = t["p_raw"]
    ph = holm(praw)
    for o in out:
        out[o]["p_holm"] = ph[o]
    return {"ref": ref, "metric": metric, "n_seeds": int(piv.shape[0]), "vs": out}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    written = []

    # ---------------- E1 / H2
    e1 = load_exp("e1_models")
    if e1 is not None:
        s = e1.groupby(["family", "budget"]).agg(
            test_acc_mean=("test_acc", "mean"), test_acc_std=("test_acc", "std"),
            test_f1_mean=("test_f1", "mean"), params=("params", "first"), bytes_fp32=("bytes_fp32", "first"),
            sec_per_epoch=("sec_per_epoch", "mean"), n=("seed", "count")).reset_index()
        s.to_csv(OUT / "e1_summary.csv", index=False)
        written.append("e1_summary.csv")
        h2 = {}
        for b in sorted(e1.budget.unique()):
            sub = e1[e1.budget == b]
            if "qikan" in set(sub.family):
                h2[str(b)] = paired_family(sub, "family", "qikan", ["mlp", "kan"], "test_acc")
                for o, t in h2[str(b)]["vs"].items():
                    t["non_inferior_0.5pt"] = bool(t["mean_diff"] >= -0.005)
        (OUT / "e1_h2.json").write_text(json.dumps(h2, indent=2), encoding="utf-8")
        written.append("e1_h2.json")
        print(s.round(4).to_string())

    # ---------------- E2
    e2 = load_exp("e2_algos")
    if e2 is not None:
        s = e2.groupby(["algo", "scheduler"]).agg(acc_final_mean=("acc_final", "mean"), acc_final_std=("acc_final", "std"),
                                                 acc_3d_mean=("acc_3d", "mean"), versions=("versions", "mean"),
                                                 bytes_MB=("bytes_down", lambda x: float(np.mean(x)) / 1e6),
                                                 n=("seed", "count")).reset_index()
        s.to_csv(OUT / "e2_summary.csv", index=False)
        written.append("e2_summary.csv")
        print(s.round(4).to_string())

    # ---------------- E3 / H1
    e3 = load_exp("e3_sched")
    if e3 is not None:
        e3["noise"] = e3.get("duration_noise_s", 0.0)
        e3 = e3.merge(last24h_mean("e3_sched"), on="rid", how="left")
        s = e3.groupby(["rate_down_bps", "scheduler", "noise"]).agg(
            acc_final_mean=("acc_final", "mean"), acc_final_std=("acc_final", "std"),
            acc_3d_mean=("acc_3d", "mean"), acc_auc_mean=("acc_auc_norm", "mean"),
            acc_last24h_mean=("acc_last24h", "mean"), acc_last24h_std=("acc_last24h", "std"),
            acc_peak_mean=("acc_peak", "mean"), acc_drop_mean=("acc_drop_from_peak", "mean"),
            down_ok=("down_ok", "mean"), down_try=("down_try", "mean"), up_ok=("up_ok", "mean"),
            bytes_total_MB=("bytes_total", lambda x: float(np.mean(x)) / 1e6) if "bytes_total" in e3 else ("bytes_down", "mean"),
            versions=("versions", "mean"), n=("seed", "count")).reset_index()
        s.to_csv(OUT / "e3_summary.csv", index=False)
        written.append("e3_summary.csv")
        print(s.round(4).to_string())
        h1 = {}
        for rate in sorted(e3.rate_down_bps.unique()):
            sub = e3[(e3.rate_down_bps == rate) & (e3.noise == 0)]
            others = [x for x in sub.scheduler.unique() if x != "window_aware"]
            for metric in ("acc_final", "acc_3d", "acc_auc_norm", "acc_last24h"):
                fam = paired_family(sub, "scheduler", "window_aware", sorted(others), metric)
                fam["decisive"] = bool(rate == DECISIVE_RATE and metric == "acc_final")
                if fam["n_seeds"] < 8 and fam["decisive"]:
                    fam["warning"] = f"chỉ {fam['n_seeds']} seed; prereg đòi 8"
                h1[f"rate{int(rate)}_{metric}"] = fam
            fr = friedman({k: g.sort_values("seed").acc_final.to_numpy() for k, g in sub.groupby("scheduler")
                           if len(g) == sub.seed.nunique()})
            h1[f"rate{int(rate)}_friedman"] = fr
        # verdict H1 tại rate quyết định — xét ĐỦ ba tiêu chí của prereg §1:
        # primary (acc@7d) + co-primary (AUC) + phải vượt sàn nhiễu seed 2σ (H3).
        d = h1.get(f"rate{DECISIVE_RATE}_acc_final", {}).get("vs", {})
        dauc = h1.get(f"rate{DECISIVE_RATE}_acc_auc_norm", {}).get("vs", {})
        floor_path = OUT / "e5_floor.json"
        floor2s = json.loads(floor_path.read_text(encoding="utf-8"))["bold_threshold_2std"] if floor_path.exists() else None
        fixed = {k: v for k, v in d.items() if k.startswith("fixed_") or k == "none_drop"}
        best_fixed = max(fixed, key=lambda k: fixed[k]["other_mean"]) if fixed else None
        bf = fixed.get(best_fixed, {}) if best_fixed else {}
        prim_ok = bool(bf and bf["mean_diff"] > 0 and bf["p_holm"] < 0.05 and bf["rank_biserial"] > 0.5)
        coprim_ok = bool(best_fixed and dauc.get(best_fixed, {}).get("mean_diff", 0) > 0)
        floor_ok = bool(floor2s is not None and bf and abs(bf["mean_diff"]) > floor2s)
        verdict = {
            "best_fixed": best_fixed,
            "H1a_primary_acc7d": prim_ok,
            "H1a_coprimary_auc": coprim_ok,
            "H1a_exceeds_2sigma_noise_floor": floor_ok,
            "H1a_CONFIRMED": bool(prim_ok and coprim_ok and floor_ok),
            "delta_acc7d": bf.get("mean_diff"), "delta_auc": dauc.get(best_fixed, {}).get("mean_diff"),
            "noise_floor_2sigma": floor2s,
            "H1b_wa_beats_permuted": bool("permuted" in d and d["permuted"]["mean_diff"] > 0 and d["permuted"]["p_holm"] < 0.05),
            "H1b_permuted_all_metrics_positive": bool(
                d.get("permuted", {}).get("mean_diff", 0) > 0 and dauc.get("permuted", {}).get("mean_diff", 0) > 0
                and h1.get(f"rate{DECISIVE_RATE}_acc_last24h", {}).get("vs", {}).get("permuted", {}).get("mean_diff", 0) > 0),
            "oracle_gap": d.get("oracle", {}).get("mean_diff"),
            "n_seeds": h1.get(f"rate{DECISIVE_RATE}_acc_final", {}).get("n_seeds"),
        }
        h1["verdict_decisive"] = verdict
        (OUT / "e3_h1.json").write_text(json.dumps(h1, indent=2, default=float), encoding="utf-8")
        written.append("e3_h1.json")
        print("[H1 ]", json.dumps(verdict))

    # ---------------- E4 / H4
    e4 = load_exp("e4_noniid")
    if e4 is not None:
        e4["alpha_s"] = e4.alpha.astype(str)
        e4["key"] = e4.partition.where(e4.partition != "dirichlet", "a" + e4.alpha_s)
        h4 = {}
        for k, sub in e4.groupby("key"):
            fam = paired_family(sub, "scheduler", "window_aware", ["fixed_topk20_q8", "none_drop"], "acc_final")
            h4[k] = fam
        signs = [v["vs"]["fixed_topk20_q8"]["mean_diff"] > 0 for v in h4.values() if "fixed_topk20_q8" in v["vs"]]
        h4["verdict"] = {"n_levels": len(signs), "n_positive_vs_ftk20": int(sum(signs)),
                         "H4_sign_holds_3_of_4": bool(sum(signs) >= 3)}
        (OUT / "e4_h4.json").write_text(json.dumps(h4, indent=2, default=float), encoding="utf-8")
        written.append("e4_h4.json")
        print("[H4 ]", json.dumps(h4["verdict"]))

    # ---------------- E5
    e5 = load_exp("e5_controls")
    if e5 is not None:
        fl = e5[e5.tag == "floor_default"]
        if len(fl):
            floor = {"n": int(len(fl)), "acc_final_mean": float(fl.acc_final.mean()), "acc_final_std": float(fl.acc_final.std(ddof=1)),
                     "acc_final_min": float(fl.acc_final.min()), "acc_final_max": float(fl.acc_final.max()),
                     "bold_threshold_2std": float(2 * fl.acc_final.std(ddof=1))}
            (OUT / "e5_floor.json").write_text(json.dumps(floor, indent=2), encoding="utf-8")
            written.append("e5_floor.json")
            print("[H3 ]", json.dumps(floor))
        s = e5.groupby(["family", "budget", "scheduler"]).agg(acc_final_mean=("acc_final", "mean"), acc_final_std=("acc_final", "std"),
                                                             bytes_fp32=("bytes_fp32", "first"), n=("seed", "count")).reset_index()
        s.to_csv(OUT / "e5_family.csv", index=False)
        written.append("e5_family.csv")
        print(s.round(4).to_string())

    # ---------------- E6 (THĂM DÒ, Amendment 2) — không kiểm định khẳng định
    e6 = load_exp("e6_ladder")
    if e6 is not None:
        e6 = e6.merge(last24h_mean("e6_ladder"), on="rid", how="left")
        s = e6.groupby(["rate_down_bps", "tag", "scheduler", "ladder"]).agg(
            acc_final_mean=("acc_final", "mean"), acc_final_std=("acc_final", "std"),
            acc_last24h_mean=("acc_last24h", "mean"), acc_auc_mean=("acc_auc_norm", "mean"),
            acc_drop_mean=("acc_drop_from_peak", "mean"), n=("seed", "count")).reset_index()
        s.insert(0, "label", "EXPLORATORY (Amendment 2)")
        s.to_csv(OUT / "e6_summary.csv", index=False)
        written.append("e6_summary.csv")
        print(s.round(4).to_string())

    write_manifest(OUT, "stats", {"experiment": "stats", "decisive_rate": DECISIVE_RATE}, extra={"outputs": written})


if __name__ == "__main__":
    main()
