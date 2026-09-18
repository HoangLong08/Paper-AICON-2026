"""Sinh paper/tables/*.tex TỪ results/ — không gõ số tay (CLAUDE.md §5.3).

    python scripts/build_tables.py

Bôi đậm CHỈ khi |Δ| > 2·std_seed (results/stats/e5_floor.json) VÀ p_holm < 0,05
(results/stats/e3_h1.json). Thiếu một trong hai file -> không bôi đậm ô nào và
caption nói rõ vì sao. Bảng từ run synthetic mang chữ PLACEHOLDER trong caption.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import os  # noqa: E402

RES = Path(os.environ.get("P5_RESULTS", ROOT / "results"))
STATS = RES / "stats"
OUT = Path(os.environ.get("P5_TABLES", ROOT / "paper" / "tables"))

SCHED_LABEL = {
    "window_aware": "Window-aware (C1)", "oracle": "Oracle (true window)", "permuted": "Permuted-schedule control",
    "none_drop": "No compression", "fixed_q8": "Fixed q8", "fixed_topk20_q8": "Fixed top-20\\% q8",
    "fixed_topk10_q4": "Fixed top-10\\% q4", "fixed_topk5_q4": "Fixed top-5\\% q4", "fixed_topk2_q4": "Fixed top-2\\% q4",
}
FAM_LABEL = {"linear": "Linear", "mlp": "MLP", "kan": "KAN (B-spline)", "qikan": "QI-KAN (Fourier, learnable $\\omega$)"}
DECISIVE_RATE = 2400


def _pm(m, s, bold=False, pct=True):
    if pd.isna(m):
        return "--"
    f = 100 if pct else 1
    txt = f"{m*f:.2f} $\\pm$ {(0 if pd.isna(s) else s)*f:.2f}"
    return f"\\textbf{{{txt}}}" if bold else txt


def _is_synthetic(exp: str) -> bool:
    p = RES / exp / "run-manifest.json"
    return p.exists() and json.loads(p.read_text(encoding="utf-8")).get("synthetic", False)


def table_e1() -> str | None:
    p = STATS / "e1_summary.csv"
    if not p.exists():
        return None
    s = pd.read_csv(p)
    ph = " [PLACEHOLDER: synthetic]" if _is_synthetic("e1_models") else ""
    L = ["\\begin{table}[t]\\centering", f"\\caption{{E1: centralized test accuracy (\\%, mean $\\pm$ std over {int(s.n.max())} seeds) "
         f"of head families at matched parameter budgets on frozen ResNet18 features. Bytes = fp32 payload.{ph}}}",
         "\\label{tab:e1}", "\\begin{tabular}{llrrr}\\toprule", "Family & Budget & Params & Bytes (KB) & Acc. (\\%) \\\\ \\midrule"]
    for _, r in s.sort_values(["budget", "family"]).iterrows():
        L.append(f"{FAM_LABEL.get(r.family, r.family)} & {int(r.budget/1000)}k & {int(r.params):,} & {r.bytes_fp32/1000:.0f} & "
                 f"{_pm(r.test_acc_mean, r.test_acc_std)} \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table}"]
    return "\n".join(L)


def table_e3() -> str | None:
    p = STATS / "e3_summary.csv"
    if not p.exists():
        return None
    s = pd.read_csv(p)
    s = s[s.noise == 0]
    h1 = json.loads((STATS / "e3_h1.json").read_text(encoding="utf-8")) if (STATS / "e3_h1.json").exists() else {}
    floor = json.loads((STATS / "e5_floor.json").read_text(encoding="utf-8")) if (STATS / "e5_floor.json").exists() else None
    can_bold = bool(h1) and floor is not None
    ph = " [PLACEHOLDER: synthetic]" if _is_synthetic("e3_sched") else ""
    why = "" if can_bold else " No cell is bolded: the seed noise floor (E5b) or the Holm-corrected tests (E3) are not yet available."
    rates = sorted(s.rate_down_bps.unique())
    L = ["\\begin{table*}[t]\\centering",
         f"\\caption{{E3: test accuracy (\\%) of the global model after 7 simulated days, mean $\\pm$ std over seeds, "
         f"by compression scheduler and downlink rate (uplink = 1/4). Bold: window-aware differs from the row by more than "
         f"$2\\sigma$ of the seed noise floor and $p_{{\\mathrm{{Holm}}}}<0.05$.{why}{ph}}}", "\\label{tab:e3}",
         "\\begin{tabular}{l" + "r" * len(rates) + "}\\toprule",
         "Scheduler & " + " & ".join(f"{r/1000:g} kbps" for r in rates) + " \\\\ \\midrule"]
    order = [k for k in SCHED_LABEL if k in set(s.scheduler)] + sorted(set(s.scheduler) - set(SCHED_LABEL))
    for sc in order:
        cells = []
        for r in rates:
            row = s[(s.scheduler == sc) & (s.rate_down_bps == r)]
            if not len(row):
                cells.append("--")
                continue
            m, sd = float(row.acc_final_mean.iloc[0]), float(row.acc_final_std.iloc[0])
            bold = False
            if can_bold and sc != "window_aware":
                t = h1.get(f"rate{int(r)}_acc_final", {}).get("vs", {}).get(sc)
                if t:
                    bold = abs(t["mean_diff"]) > floor["bold_threshold_2std"] and t["p_holm"] < 0.05 and t["mean_diff"] > 0
            cells.append(_pm(m, sd, bold))
        L.append(f"{SCHED_LABEL.get(sc, sc)} & " + " & ".join(cells) + " \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table*}"]
    return "\n".join(L)


def table_e5c() -> str | None:
    p = STATS / "e5_family.csv"
    if not p.exists():
        return None
    s = pd.read_csv(p)
    ph = " [PLACEHOLDER: synthetic]" if _is_synthetic("e5_controls") else ""
    cap_up = None
    capf = RES / "e0_orbit" / "capacity_table.csv"
    if capf.exists():
        c = pd.read_csv(capf)
        row = c[c.rate_down_bps == 2400]
        if len(row):
            cap_up = int(row.cap_up_median_B.iloc[0])
    capnote = (f" The median uplink window at this rate carries {cap_up/1024:.1f}\\,KiB, so a payload below that line "
               f"needs no compression at all.") if cap_up else ""
    L = ["\\begin{table}[t]\\centering", f"\\caption{{E5c: matched-parameter control inside the FL simulation "
         f"(2.4 kbps, FedBuff, Dirichlet 0.5): test accuracy (\\%) after 7 simulated days, and the fp32 payload of one "
         f"model update.{capnote}{ph}}}", "\\label{tab:e5c}",
         "\\begin{tabular}{llrrr}\\toprule",
         "Family & Params & Payload (KB) & No compression & Window-aware \\\\ \\midrule"]
    # Cấu hình mặc định (QI-KAN 19,5k) chạy ở E3 chứ không ở lưới E5 -> lấy sang cho đủ bảng
    e3 = pd.read_csv(STATS / "e3_summary.csv") if (STATS / "e3_summary.csv").exists() else None

    def _from_e3(sched):
        if e3 is None:
            return None
        r = e3[(e3.rate_down_bps == 2400) & (e3.noise == 0) & (e3.scheduler == sched)]
        return (float(r.acc_final_mean.iloc[0]), float(r.acc_final_std.iloc[0])) if len(r) else None

    for (fam, b), g in sorted(s.groupby(["family", "budget"]), key=lambda kv: kv[0][1]):
        def cell(sc):
            r = g[g.scheduler == sc]
            if len(r):
                return _pm(r.acc_final_mean.iloc[0], r.acc_final_std.iloc[0])
            if fam == "qikan" and b == 19500:
                v = _from_e3(sc)
                if v:
                    return _pm(*v)
            return "--"
        by = float(g.bytes_fp32.iloc[0])
        L.append(f"{FAM_LABEL.get(fam, fam)} & {int(by/4):,} & {by/1000:.1f} & {cell('none_drop')} & {cell('window_aware')} \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table}"]
    return "\n".join(L)


def table_h1() -> str | None:
    """Bảng kiểm định H1 tại rate quyết định: hiệu, CI bootstrap, p_Holm, effect size,
    trên CẢ BA chỉ số (primary, co-primary, thăm dò) để không giấu chiều ngược."""
    p = STATS / "e3_h1.json"
    if not p.exists():
        return None
    h = json.loads(p.read_text(encoding="utf-8"))
    key = f"rate{DECISIVE_RATE}_acc_final"
    if key not in h:
        return None
    n = h[key]["n_seeds"]
    floor = 2.0 / (2.0 ** n)
    n_tests = sum(1 for v in h[key]["vs"].values() if v["p_raw"] == v["p_raw"])
    holm_floor = min(1.0, floor * n_tests)
    order = ["oracle", "fixed_q8", "permuted", "fixed_topk10_q4", "fixed_topk5_q4",
             "fixed_topk2_q4", "none_drop", "fixed_topk20_q8"]
    L = ["\\begin{table}[t]\\centering",
         f"\\caption{{H1 at the decisive rate (2.4 kbps), $n={n}$ seeds, paired Wilcoxon signed-rank with "
         f"Holm correction over the {n_tests} preregistered comparisons. $\\Delta$ = window-aware minus the row, in "
         f"accuracy points; CI is a 95\\% bootstrap interval on the paired mean difference. The smallest attainable "
         f"$p_{{\\mathrm{{Holm}}}}$ at this $n$ and family size is {holm_floor:.4f}. "
         f"acc@7d is the primary endpoint, AUC the co-primary, last-24h an exploratory stability measure.}}",
         "\\label{tab:h1}", "\\begin{tabular}{lrrrrr}\\toprule",
         "Compared with & $\\Delta$ acc@7d & 95\\% CI & $p_{\\mathrm{Holm}}$ & $r_{\\mathrm{rb}}$ & $\\Delta$ AUC \\\\ \\midrule"]
    auc = h.get(f"rate{DECISIVE_RATE}_acc_auc_norm", {}).get("vs", {})
    for k in order:
        v = h[key]["vs"].get(k)
        if not v:
            continue
        ci = v["ci95_mean_diff"]
        ph = "--" if v["p_holm"] != v["p_holm"] else f"{v['p_holm']:.4f}"
        da = auc.get(k, {}).get("mean_diff")
        L.append(f"{SCHED_LABEL.get(k, k)} & {v['mean_diff']*100:+.2f} & "
                 f"[{ci[0]*100:+.2f}, {ci[1]*100:+.2f}] & {ph} & {v['rank_biserial']:+.2f} & "
                 f"{'--' if da is None else f'{da*100:+.2f}'} \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table}"]
    return "\n".join(L)


def table_e4() -> str | None:
    p = RES / "e4_noniid" / "metrics.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    d["key"] = d.apply(lambda r: "geo (GeoTIFF k-means)" if r.partition == "geo"
                       else ("IID" if str(r.alpha) in ("inf", "IID") else f"Dirichlet $\\alpha={r.alpha}$"), axis=1)
    g = d.groupby(["key", "scheduler"]).acc_final.agg(["mean", "std"]).reset_index()
    jsd = d.groupby("key").part_jsd_mean.mean()
    L = ["\\begin{table}[t]\\centering",
         "\\caption{E4: label-skew sweep (2.4 kbps, FedBuff, QI-KAN). Test accuracy (\\%) after 7 simulated days. "
         "JSD is the mean Jensen--Shannon divergence between a client's label distribution and the global one. "
         "The fixed baseline here was preregistered as top-20\\% q8, which E3 later showed to be the weakest level; "
         "this table therefore shows only that window-aware beats a weak fixed baseline.}",
         "\\label{tab:e4}", "\\begin{tabular}{lrrrr}\\toprule",
         "Partition & JSD & No compression & Fixed top-20\\% q8 & Window-aware \\\\ \\midrule"]
    for k in sorted(g.key.unique(), key=lambda s: ("geo" in s, s)):
        def cell(sc):
            r = g[(g.key == k) & (g.scheduler == sc)]
            return _pm(r["mean"].iloc[0], r["std"].iloc[0]) if len(r) else "--"
        L.append(f"{k} & {jsd[k]:.3f} & {cell('none_drop')} & {cell('fixed_topk20_q8')} & {cell('window_aware')} \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table}"]
    return "\n".join(L)


def table_e6() -> str | None:
    p = STATS / "e6_summary.csv"
    if not p.exists():
        return None
    s = pd.read_csv(p)
    L = ["\\begin{table}[t]\\centering",
         "\\caption{E6 (\\textbf{exploratory}, preregistration Amendment 2; not used to support H1): extending the "
         "compression ladder with dense 4-bit quantisation. Test accuracy (\\%) after 7 simulated days, mean $\\pm$ std over seeds.}",
         "\\label{tab:e6}", "\\begin{tabular}{llrr}\\toprule",
         "Rate & Configuration & Acc. (\\%) & Drop from peak (pts) \\\\ \\midrule"]
    for r, g in s.groupby("rate_down_bps"):
        for _, row in g.sort_values("acc_final_mean", ascending=False).iterrows():
            L.append(f"{r/1000:g} kbps & {row.tag} & {_pm(row.acc_final_mean, row.acc_final_std)} & "
                     f"{row.acc_drop_mean*100:.1f} \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table}"]
    return "\n".join(L)


def table_e0() -> str | None:
    p = RES / "e0_orbit" / "pass_stats.csv"
    if not p.exists():
        return None
    s = pd.read_csv(p)
    L = ["\\begin{table}[t]\\centering", "\\caption{E0: visibility statistics over 7 simulated days, 4 ground stations, "
         "10$^\\circ$ elevation mask (Skyfield/SGP4). Planet: 20 Flock satellites from a CelesTrak snapshot; Walker: synthetic 4$\\times$5 at 550 km.}",
         "\\label{tab:e0}", "\\begin{tabular}{lrrrrr}\\toprule",
         "Constellation & Passes & Passes/sat/day & Median (s) & p10--p90 (s) & Contact (\\%) \\\\ \\midrule"]
    for _, r in s.iterrows():
        L.append(f"{r.constellation} & {int(r.n_pass):,} & {r.pass_per_sat_per_day:.1f} & {r.duration_median_s:.0f} & "
                 f"{r.duration_p10_s:.0f}--{r.duration_p90_s:.0f} & {r.contact_fraction*100:.1f} \\\\")
    L += ["\\bottomrule\\end{tabular}\\end{table}"]
    return "\n".join(L)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("e0", table_e0), ("e1", table_e1), ("e3", table_e3), ("h1", table_h1),
                     ("e4", table_e4), ("e5c", table_e5c), ("e6", table_e6)):
        t = fn()
        if t is None:
            print(f"[skip] {name}: chưa có stats")
            continue
        (OUT / f"tab_{name}.tex").write_text(t + "\n", encoding="utf-8")
        print(f"[ok  ] paper/tables/tab_{name}.tex")


if __name__ == "__main__":
    main()
