"""Bảng LaTeX (booktabs, khổ IEEE) + macros cho bản journal, từ results/j/stats.

    python scripts/build_tables_journal.py      # -> journal/tables/*.tex
    P5_J=<dir> P5_TAB=<dir> python scripts/build_tables_journal.py

Quy tắc (Amendment 4): chỉ bảng khẳng định (R1, R2, H5, H7) được bôi đậm, theo luật
H3 (|Δ| > 2σ và p_Holm < 0,05). Bảng thăm dò ghi "Exploratory" trong caption, không
bôi đậm. Mọi caption ghi n (số seed). Accuracy in theo % với 1 chữ số thập phân.
Số trong văn xuôi đi qua `macros.tex`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
J = Path(os.environ.get("P5_J", ROOT / "results" / "j"))
TAB = Path(os.environ.get("P5_TAB", ROOT / "journal" / "tables"))
CELLS = pd.read_csv(J / "stats" / "cells.csv")
CONF = json.loads((J / "stats" / "confirmatory.json").read_text(encoding="utf-8"))
EX = pd.read_csv(J / "stats" / "paired_explore.csv") if (J / "stats" / "paired_explore.csv").exists() else None

LABEL = {"wa": "Window-aware (prereg.)", "wa_ext": "Window-aware (Pareto)", "wa_dense": "Window-aware (dense)",
         "wa_skip8": "Window-aware (q8 or skip)", "wa_skip4": "Window-aware (q4 or skip)", "oracle": "Oracle",
         "perm": "Permuted control", "perm_ext": "Permuted (Pareto)", "perm_dense": "Permuted (dense)",
         "q8": "Fixed 8-bit", "q4": "Fixed 4-bit", "q2": "Fixed 2-bit", "tk20": "Top-20\\% 8-bit",
         "tk10": "Top-10\\% 4-bit", "tk5": "Top-5\\% 4-bit", "tk2": "Top-2\\% 4-bit", "none": "No compression"}


def cell(g, t):
    r = CELLS[(CELLS.group == g) & (CELLS.tag == t)]
    return None if not len(r) or r.iloc[0].n == 0 else r.iloc[0]


def pm(r, metric="acc_final", digits=1):
    if r is None or pd.isna(r.get(f"{metric}_mean")):
        return "--"
    m, s = 100 * r[f"{metric}_mean"], 100 * r[f"{metric}_std"]
    return f"{m:.{digits}f} $\\pm$ {s:.{digits}f}" if np.isfinite(s) else f"{m:.{digits}f}"


def nstr(r):
    return "--" if r is None else str(int(r.n))


def pfmt(p):
    if p is None or (isinstance(p, float) and not np.isfinite(p)):
        return "--"
    return f"{p:.1e}" if p < 1e-3 else f"{p:.3f}"


def table(name, caption, label, colspec, header, rows, note=None, wide=False):
    env = "table*" if wide else "table"
    L = [f"\\begin{{{env}}}[t]", "\\centering", f"\\caption{{{caption}}}", f"\\label{{{label}}}", "\\footnotesize",
         "\\setlength{\\tabcolsep}{4pt}",
         f"\\begin{{adjustbox}}{{max width=\\{'textwidth' if wide else 'linewidth'}}}",
         f"\\begin{{tabular}}{{{colspec}}}", "\\toprule", header + " \\\\", "\\midrule"]
    L += [r if r.startswith("\\") else r + " \\\\" for r in rows]
    L += ["\\bottomrule", "\\end{tabular}", "\\end{adjustbox}"]
    if note:
        L += [f"\\par\\smallskip\\parbox{{\\linewidth}}{{\\scriptsize {note}}}"]
    L += [f"\\end{{{env}}}", ""]
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / f"{name}.tex").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(f"[tab ] {name}")


# ----------------------------------------------------------------------------- khẳng định

def tab_R1():
    r1 = CONF.get("R1", {})
    if "family" not in r1:
        return
    ref = cell("E3", "wa_r2400")
    rows = [f"{LABEL['wa']} (reference) & {pm(ref)} & -- & {pm(ref, 'acc_auc_norm')} & -- & {pm(ref, 'acc_last24h')} & --"]
    sig2 = r1["floor_2sigma"]
    for a in ("perm", "q8", "tk20", "tk10", "tk5", "tk2", "none"):
        r = cell("E3", f"{a}_r2400")
        cols = []
        for mt in ("acc_final", "acc_auc_norm", "acc_last24h"):
            t = r1["family"][mt].get(a, {})
            d = t.get("mean_diff")
            ds = "--" if d is None else f"{100*d:+.1f}"
            if d is not None and abs(d) > sig2 and (t.get("p_holm") or 1) < 0.05:
                ds = f"\\textbf{{{ds}}}"
            cols += [pm(r, mt), f"{ds} ({pfmt(t.get('p_holm'))})"]
        rows.append(f"{LABEL[a]} & " + " & ".join(cols))
    v = (f"R1a (window-aware beats best fixed = {LABEL[r1['best_fixed']]}): "
         f"\\textbf{{{'confirmed' if r1['R1a_confirmed'] else 'not confirmed'}}}; "
         f"R1b (beats permuted control): \\textbf{{{'confirmed' if r1['R1b_confirmed'] else 'not confirmed'}}}. "
         f"Bold: $|\\Delta| > 2\\sigma = {100*sig2:.1f}$ points and $p_\\mathrm{{Holm}}<0.05$.")
    table("tab_R1", "Replication of H1 at 2.4\\,kbps (confirmatory, $n=16$ seeds, deterministic harness). "
          "Accuracy in \\%, mean $\\pm$ s.d.; $\\Delta$ = window-aware $-$ arm, paired Wilcoxon, Holm over 7 arms "
          "per metric ($p_\\mathrm{Holm}$ in parentheses).", "tab:R1",
          "lcccccc", "Arm & acc@7d & $\\Delta$ & AUC & $\\Delta$ & last 24\\,h & $\\Delta$", rows, v, wide=True)


def tab_confirm():
    rows = []
    r1 = CONF.get("R1", {})
    if "family" in r1:
        t = r1["family"]["acc_final"][r1["best_fixed"]]
        rows.append(f"R1a & WA $>$ best fixed ({LABEL[r1['best_fixed']]}), acc@7d & 0--15 & {100*t['mean_diff']:+.2f} "
                    f"& {pfmt(t['p_holm'])} & {'yes' if r1['R1a_confirmed'] else 'no'}")
        t = r1["family"]["acc_final"]["perm"]
        rows.append(f"R1b & WA $>$ permuted control, acc@7d & 0--15 & {100*t['mean_diff']:+.2f} & {pfmt(t['p_holm'])} "
                    f"& {'yes' if r1['R1b_confirmed'] else 'no'}")
    r2 = CONF.get("R2", {})
    for k, lab in (("wa_vs_perm", "RESISC45: WA $>$ permuted (prereg.)"),
                   ("waext_vs_permext", "RESISC45: WA $>$ permuted (Pareto)")):
        t = r2.get("tests", {}).get(k)
        if t and t.get("mean_diff") is not None:
            rows.append(f"R2 & {lab} & 0--15 & {100*t['mean_diff']:+.2f} & {pfmt(t.get('p_holm'))} & "
                        f"{'yes' if r2['R2_confirmed'][k] else 'no'}")
    h5 = CONF.get("H5", {})
    t = h5.get("tests", {}).get("acc_auc_norm")
    if t and t.get("mean_diff") is not None:
        rows.append(f"H5 & WA Pareto $>$ WA prereg., AUC & 5--15 & {100*t['mean_diff']:+.2f} & {pfmt(t.get('p_holm'))} "
                    f"& {'yes' if h5['H5_confirmed'] else 'no'}")
    h7 = CONF.get("H7", {}).get("by_ratio", {})
    for u, lab in (("0p125", "1/8"), ("0p25", "1/4"), ("0p5", "1/2"), ("1", "1")):
        d = h7.get(u)
        if d and d["test"].get("mean_diff") is not None:
            rows.append(f"H7 & uplink {lab}: best linear ({d['best_linear'].replace('_', '-')}) $>$ best QI-KAN "
                        f"({d['best_qikan'].replace('_', '-')}) & 8--15 & {100*d['test']['mean_diff']:+.2f} & "
                        f"{pfmt(d['test'].get('p_holm'))} & {'yes' if d['H7_confirmed'] else 'no'}")
    if rows:
        table("tab_confirmatory", "Confirmatory tests of the journal extension (preregistration Amendment 4). "
              "$\\Delta$ in accuracy points (AUC points for H5); seeds used for the test in column 3 "
              "(H5 and H7 use seeds not seen when the hypothesis was formed).", "tab:confirm",
              "llcccc", "Test & Statement & Seeds & $\\Delta$ & $p_\\mathrm{Holm}$ & Confirmed", rows, wide=True)


# ----------------------------------------------------------------------------- thăm dò

def tab_E3():
    rates = (1200, 2400, 9600, 38400)
    rows = []
    for a in ("wa", "perm", "q8", "tk20", "tk10", "tk5", "tk2", "none"):
        rows.append(f"{LABEL[a]} & " + " & ".join(pm(cell("E3", f"{a}_r{r}")) for r in rates))
    table("tab_E3", "Accuracy at day 7 (\\%) by scheduler and downlink rate (uplink = rate/4), QI-KAN 19.5k, "
          "FedBuff $K{=}4$, Dirichlet 0.5, $n=16$. The 2.4\\,kbps column is confirmatory (Table~\\ref{tab:R1}); "
          "other rates are exploratory.", "tab:E3", "lcccc",
          "Scheduler & 1.2\\,kbps & 2.4\\,kbps & 9.6\\,kbps & 38.4\\,kbps", rows)


def _grid(name, caption, label, group, row_keys, col_keys, tagf, row_lab, col_lab, metric="acc_final", wide=False):
    rows = [f"{row_lab(rk)} & " + " & ".join(pm(cell(group, tagf(rk, ck)), metric) for ck in col_keys)
            for rk in row_keys]
    table(name, caption, label, "l" + "c" * len(col_keys), " & ".join([""] + [col_lab(c) for c in col_keys]), rows,
          wide=wide)


def tab_A1():
    rows = []
    for a in ("wa", "wa_ext", "wa_dense", "wa_skip4", "wa_skip8", "perm", "perm_ext", "perm_dense", "q8", "q4", "q2"):
        cs = [cell("A1", f"r{r}_{a}") for r in (1200, 2400)]
        rows.append(f"{LABEL[a]} & " + " & ".join(f"{pm(c)} & {pm(c, 'acc_auc_norm')}" for c in cs))
    table("tab_A1", "Exploratory ablation A1: composition of the compression ladder, $n=16$. "
          "Prereg.: none, q8, top-k levels; Pareto: none, q8, q4, top-10/5/2\\%; dense: none, q8, q4, q2; "
          "``q$b$ or skip'': send at most $b$-bit dense, otherwise skip the pass. H5 (Pareto $>$ prereg. on AUC "
          "at 2.4\\,kbps) is confirmatory, Table~\\ref{tab:confirm}.", "tab:A1", "lcccc",
          "Policy & acc@7d, 1.2 & AUC, 1.2 & acc@7d, 2.4 & AUC, 2.4", rows, wide=True)


def tab_A2A3():
    rows = []
    for tag, lab in (("wa", "WA both directions (prereg.)"), ("wa_down_q8_up", "WA down, q8 up"),
                     ("q8_down_wa_up", "q8 down, WA up"), ("wa_ext", "WA both directions (Pareto)"),
                     ("waext_down_q8_up", "WA (Pareto) down, q8 up"), ("q8_down_waext_up", "q8 down, WA (Pareto) up"),
                     ("q8", "q8 both directions")):
        c = cell("A2", tag)
        rows.append(f"{lab} & {pm(c)} & {pm(c, 'acc_auc_norm')} & {pm(c, 'acc_last24h')}")
    table("tab_A2", "Exploratory ablation A2: window-aware scheduling in one direction only, 2.4\\,kbps, $n=16$. "
          "Down = satellite-to-ground update, up = ground-to-satellite global delta.", "tab:A2", "lccc",
          "Policy & acc@7d & AUC & last 24\\,h", rows)
    rows = []
    for a in ("wa", "wa_ext", "q8", "tk20", "tk5"):
        rows.append(f"{LABEL[a]} & " + " & ".join(pm(cell("A3", f"ef{e}_{a}")) for e in ("both", "client", "server", "none")))
    table("tab_A3", "Exploratory ablation A3: error feedback (EF) on both sides, client only, server only, or off; "
          "acc@7d (\\%), 2.4\\,kbps, $n=16$. Server-side EF double-counts the residual in this harness "
          "(Amendment~5): ``both'' and ``server'' are the flawed design, ``client'' is the correct one "
          "(Table~\\ref{tab:F1}).", "tab:A3", "lcccc", "Policy & EF both & client & server & off", rows)


def cell_h(h):
    r = CELLS[CELLS.cfg_hash == h]
    r = r[r.n > 0]
    return None if not len(r) else r.iloc[0]


def tab_F():
    p = J / "stats" / "sensitivity_F.json"
    if not p.exists():
        return
    S = json.loads(p.read_text(encoding="utf-8"))
    if "ef_modes" not in S:
        return
    arms = ("wa", "wa_ext", "perm", "q8", "q4", "tk20", "tk5")
    rows = []
    for a in arms:
        cs = [cell("F1", f"r{r}_efclient_{a}") for r in (1200, 2400, 9600)]
        one = cell("F1", f"gssvalbard_efclient_{a}")
        rows.append(f"{LABEL[a]} & " + " & ".join(f"{pm(c)} & {pm(c, 'acc_auc_norm')}" for c in cs)
                    + f" & {pm(one)}")
    table("tab_F1", "Sensitivity analysis F1 (Amendment~5, exploratory): the core comparison rerun with the "
          "correct error-feedback design (client-side EF only), EuroSAT, QI-KAN 19.5k, $n=16$. "
          "acc@7d and normalised AUC (\\%) per downlink rate; last column: one ground station (Svalbard), "
          "2.4\\,kbps.", "tab:F1", "lccccccc",
          "Policy & acc, 1.2 & AUC, 1.2 & acc, 2.4 & AUC, 2.4 & acc, 9.6 & AUC, 9.6 & 1 station", rows, wide=True)
    rows = []
    keys = [("eurosat_r2400", "EuroSAT"), ("resisc45_qikan", "RESISC45")]
    for a in ("wa", "wa_ext", "perm", "q8", "q4", "tk20", "tk5"):
        parts = []
        for pre, _ in keys:
            m = S["ef_modes"].get(f"{pre}_{a}")
            for mode in ("both", "client", "none"):
                parts.append(pm(cell_h(m[mode]["cfg_hash"])) if m else "--")
        rows.append(f"{LABEL[a]} & " + " & ".join(parts))
    table("tab_F2", "Sensitivity analysis F2 (Amendment~5, exploratory): the same configuration under the three "
          "error-feedback modes, acc@7d (\\%), 2.4\\,kbps, $n=16$. Both = preregistered design (server residual "
          "double-counted), client = correct design, none = no EF. RESISC45 uses QI-KAN $\\approx$25k.",
          "tab:F2", "lcccccc",
          "Policy & EuroSAT both & client & none & RESISC45 both & client & none", rows, wide=True)


def tab_B():
    rates = (1200, 1800, 2400, 3600, 4800, 9600)
    _grid("tab_B1", "Exploratory B1: acc@7d (\\%) by policy and downlink rate (uplink = rate/4), QI-KAN 19.5k, $n=16$.",
          "tab:B1", "B1", ("wa", "wa_ext", "perm_ext", "q8", "q4", "q2", "none"), rates,
          lambda a, r: f"r{r}_{a}", lambda a: LABEL[a], lambda r: f"{r/1000:g}", wide=True)
    ratios = (("0p125", "1/8"), ("0p25", "1/4"), ("0p5", "1/2"), ("1", "1"))
    rows = []
    for key, lab in (("wa", "QI-KAN, " + LABEL["wa"]), ("wa_ext", "QI-KAN, " + LABEL["wa_ext"]),
                     ("q8", "QI-KAN, " + LABEL["q8"]), ("q4", "QI-KAN, " + LABEL["q4"]), ("none", "QI-KAN, no compr."),
                     ("linear_none", "Linear, no compr."), ("linear_wa_ext", "Linear, WA (Pareto)"),
                     ("mlp_none", "MLP 19.5k, no compr."), ("mlp_wa_ext", "MLP 19.5k, WA (Pareto)")):
        rows.append(f"{lab} & " + " & ".join(pm(cell("B2", f"u{u}_{key}")) for u, _ in ratios))
    table("tab_B2", "B2: acc@7d (\\%) by uplink/downlink rate ratio (downlink 2.4\\,kbps), $n=16$. "
          "H7 (confirmatory, seeds 8--15) compares the best linear arm with the best compressed QI-KAN arm "
          "per ratio, Table~\\ref{tab:confirm}.", "tab:B2", "lcccc",
          "Head and policy & 1/8 & 1/4 & 1/2 & 1", rows, wide=True)
    _grid("tab_B3", "Exploratory B3: small uncompressed head vs. larger compressed head, acc@7d (\\%), $n=16$.",
          "tab:B3", "B3", ("linear_none", "linear_wa_ext", "mlp_none", "mlp_wa_ext"), rates,
          lambda k, r: f"r{r}_{k}", lambda k: k.replace("_", " ").replace("wa ext", "WA (Pareto)"),
          lambda r: f"{r/1000:g}", wide=True)


def tab_E4():
    lv = (("a0p1", "$\\alpha{=}0.1$"), ("a0p5", "$0.5$"), ("a1", "$1$"), ("ainf", "IID"), ("geo", "geo"))
    _grid("tab_E4", "Exploratory E4: label skew. acc@7d (\\%), 2.4\\,kbps, $n=16$. Fixed 8-bit is added as a baseline "
          "(the conference version compared only against top-20\\% 8-bit).", "tab:E4", "E4",
          ("wa", "wa_ext", "q8", "tk20", "none"), [k for k, _ in lv], lambda a, k: f"{k}_{a}",
          lambda a: LABEL[a], lambda k: dict(lv)[k])


def tab_E5c():
    rows = []
    for fam, bud, lab in (("linear", None, "Linear (5.1k)"), ("mlp", 19500, "MLP 19.5k"), ("kan", 19500, "KAN 19.5k"),
                          ("qikan", 19500, "QI-KAN 19.5k"), ("mlp", 80000, "MLP 80k"), ("kan", 80000, "KAN 80k"),
                          ("qikan", 80000, "QI-KAN 80k")):
        tags = [f"{fam}_{a}" if bud is None else f"{fam}_b{bud}_{a}" for a in ("none", "wa", "wa_ext")]
        rows.append(f"{lab} & " + " & ".join(pm(cell("E5c", t)) for t in tags))
    table("tab_E5c", "Exploratory E5c: head family and size vs. compression policy, acc@7d (\\%), 2.4\\,kbps, $n=16$.",
          "tab:E5c", "lccc", "Head & No compression & WA (prereg.) & WA (Pareto)", rows)


def tab_C():
    rows = []
    for g, tag, lab in (("E3", "wa_r2400", "Planet, 4 stations (reference)"), ("C1", "Pwalker_{a}", "Walker 4$\\times$5"),
                        ("C1", "gssvalbard+punta_arenas_{a}", "Planet, 2 stations"),
                        ("C1", "gssvalbard_{a}", "Planet, 1 station (Svalbard)"),
                        ("C2", "K2_{a}", "FedBuff $K{=}2$"), ("C2", "K8_{a}", "FedBuff $K{=}8$"),
                        ("C2", "swnone_{a}", "No staleness weight"), ("C4", "{a}", "Horizon 14 days")):
        cs = []
        for a in ("wa", "wa_ext", "q8", "none"):
            if g == "E3":
                c = cell("E3", f"{a}_r2400") if a != "wa_ext" else cell("A1", "r2400_wa_ext")
            else:
                c = cell(g, tag.format(a=a))
            cs.append(pm(c))
        rows.append(f"{lab} & " + " & ".join(cs))
    table("tab_C", "Exploratory robustness checks C1, C2 and C4: acc@7d (\\%) at the final simulated time, 2.4\\,kbps, $n=16$.",
          "tab:C", "lcccc", "Setting & WA (prereg.) & WA (Pareto) & Fixed 8-bit & No compr.", rows, wide=True)
    rows = []
    for mg in ("0", "0p1", "0p2"):
        rows.append(f"WA prereg., margin {mg.replace('p', '.')} & " + " & ".join(
            pm(cell("C3", f"wa_m{mg}_n{s}")) for s in (0, 15, 30, 60)))
    for mg in ("0", "0p1"):
        rows.append(f"WA Pareto, margin {mg.replace('p', '.')} & " + " & ".join(
            pm(cell("C3", f"wa_ext_m{mg}_n{s}")) if s != 15 else "--" for s in (0, 15, 30, 60)))
    rows.append("Fixed 8-bit & " + " & ".join(pm(cell("C3", f"q8_n{s}")) if s in (30, 60) else
                                             (pm(cell("E3", "q8_r2400")) if s == 0 else "--") for s in (0, 15, 30, 60)))
    table("tab_C3", "Exploratory C3: window-length prediction error $\\sigma$ (s) and safety margin; acc@7d (\\%), $n=16$.",
          "tab:C3", "lcccc", "Policy & $\\sigma{=}0$ & 15 & 30 & 60", rows)


def tab_D():
    rows = []
    for fam, lab in (("linear", "Linear (23.1k)"), ("mlp", "MLP 25k"), ("qikan", "QI-KAN 25k")):
        rows.append(f"{lab} & " + " & ".join(pm(cell("D", f"{fam}_{a}")) for a in ("none", "wa", "wa_ext", "perm",
                                                                                   "perm_ext", "q8", "q4")))
    rows.append("\\midrule")
    for fam, lab in (("linear", "Linear, 9.6\\,kbps"), ("mlp", "MLP, 9.6\\,kbps"), ("qikan", "QI-KAN, 9.6\\,kbps")):
        rows.append(f"{lab} & " + " & ".join(pm(cell("D", f"r9600_{fam}_{a}")) if a in ("none", "wa_ext", "q8") else "--"
                                             for a in ("none", "wa", "wa_ext", "perm", "perm_ext", "q8", "q4")))
    table("tab_D", "Second dataset (RESISC45, 45 classes): acc@7d (\\%), 2.4\\,kbps unless noted, $n=16$. "
          "R2 (window-aware vs.\\ permuted, QI-KAN) is confirmatory, Table~\\ref{tab:confirm}.", "tab:D",
          "lccccccc", "Head & None & WA & WA (Par.) & Perm. & Perm. (Par.) & 8-bit & 4-bit", rows, wide=True)


def tab_E1():
    rows = []
    for g, ds, buds in (("E1", "EuroSAT", (19500, 80000, 320000)), ("D-E1", "RESISC45", (25000, 80000, 320000))):
        for fam, lab in (("linear", "Linear"), ("mlp", "MLP"), ("kan", "KAN"), ("qikan", "QI-KAN")):
            cs = [cell(g, "linear")] if fam == "linear" else [cell(g, f"{fam}_b{b}") for b in buds]
            vals = [pm(c, "test_acc", 2) for c in cs] + (["--", "--"] if fam == "linear" else [])
            rows.append(f"{ds} & {lab} & " + " & ".join(vals))
        rows.append("\\midrule")
    rows = rows[:-1]
    table("tab_E1", "Centralised accuracy (\\%) of each head family at matched parameter budgets (frozen ResNet-18 features, "
          "30 epochs, selection on validation), $n=16$. Budgets: EuroSAT 19.5k/80k/320k; RESISC45 25k/80k/320k "
          "(linear: 5.1k and 23.1k).", "tab:E1", "llccc", "Dataset & Head & small & 80k & 320k", rows)
    rows = []
    for fam, lab in (("linear", "Linear"), ("mlp", "MLP"), ("kan", "KAN"), ("qikan", "QI-KAN")):
        rows.append(f"{lab} & " + " & ".join(pm(cell("E1b", f"{fam}_lr{lr}"), "test_acc", 2)
                                             for lr in ("0p0003", "0p001", "0p003")))
    rows.append("\\midrule")
    rows.append("QI-KAN, $n_\\mathrm{freq}$ = 1 / 3 / 5 / 8 & \\multicolumn{3}{c}{" + " / ".join(
        pm(cell("E1b", f"qikan_nf{k}"), "test_acc", 1) for k in (1, 3, 5, 8)) + "}")
    table("tab_E1b", "Exploratory E1b: fairness of the negative QI-KAN result. Centralised test accuracy (\\%) at the "
          "19.5k budget for three Adam learning rates, and QI-KAN with 1--8 Fourier frequencies, $n=16$.",
          "tab:E1b", "lccc", "Head & lr $3\\cdot10^{-4}$ & $10^{-3}$ & $3\\cdot10^{-3}$", rows)


def tab_E2():
    rows = []
    for algo, lab in (("fedavg", "FedAvg"), ("fedprox", "FedProx ($\\mu{=}0.01$)"), ("fedbuff", "FedBuff ($K{=}4$)")):
        rows.append(f"{lab} & " + " & ".join(pm(cell("E2", f"{algo}_{a}")) for a in ("none", "wa", "wa_ext", "q8")))
    table("tab_E2", "Exploratory E2: FL algorithm $\\times$ compression policy, acc@7d (\\%), 2.4\\,kbps, $n=16$.",
          "tab:E2", "lcccc", "Algorithm & No compr. & WA (prereg.) & WA (Pareto) & Fixed 8-bit", rows)


def macros():
    M = {}
    r1 = CONF.get("R1", {})
    if "family" in r1:
        M["jSigmaWa"] = f"{100*r1['sigma_wa_acc_final']:.2f}"
        M["jFloorTwoSigma"] = f"{100*r1['floor_2sigma']:.2f}"
        for a, t in r1["family"]["acc_final"].items():
            M[f"jDAcc{a.capitalize()}"] = f"{100*t['mean_diff']:+.2f}"
        for a, t in r1["family"]["acc_auc_norm"].items():
            M[f"jDAuc{a.capitalize()}"] = f"{100*t['mean_diff']:+.2f}"
        M["jROneA"] = "confirmed" if r1["R1a_confirmed"] else "not confirmed"
        M["jROneB"] = "confirmed" if r1["R1b_confirmed"] else "not confirmed"
    for g, t, k in (("E3", "wa_r2400", "jAccWa"), ("E3", "q8_r2400", "jAccQEight"), ("E3", "perm_r2400", "jAccPerm"),
                    ("A1", "r2400_wa_ext", "jAccWaExt"), ("A1", "r2400_q4", "jAccQFour"),
                    ("E5c", "linear_none", "jAccLinearNone")):
        c = cell(g, t)
        if c is not None:
            M[k] = f"{100*c.acc_final_mean:.1f}"
    M["jNSeeds"] = "16"
    L = ["% SINH TỰ ĐỘNG bởi scripts/build_tables_journal.py — không sửa tay"]
    words = "Zero One Two Three Four Five Six Seven Eight Nine".split()

    def safe(k):  # tên lệnh TeX không được chứa chữ số
        return "".join(words[int(ch)] if ch.isdigit() else ch for ch in k)

    L += [f"\\newcommand{{\\{safe(k)}}}{{{v}}}" for k, v in sorted(M.items())]
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / "macros.tex").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"[tab ] macros ({len(M)})")


def main():
    for f in (tab_confirm, tab_R1, tab_E3, tab_A1, tab_A2A3, tab_F, tab_B, tab_E4, tab_E5c, tab_C, tab_D, tab_E1, tab_E2,
              macros):
        try:
            f()
        except Exception as e:
            import traceback
            print(f"[FAIL] {f.__name__}: {type(e).__name__}: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    main()
