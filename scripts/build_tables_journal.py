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
    if any("$\\pm$" in r for r in rows) and "s.d." not in caption:
        caption += " Entries: mean $\\pm$ s.d. over seeds."
    import re
    rows = [re.sub(r"(?<=[\s\[(])-(?=\d)", "$-$", r) for r in rows]   # dấu trừ toán học, không phải gạch nối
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
            if d is not None and abs(d) > sig2 and (t.get("p_holm") or 1) < 0.05 and not a.startswith("tk"):
                ds = f"\\textbf{{{ds}}}"
            cols += [pm(r, mt), f"{ds} ({pfmt(t.get('p_holm'))})"]
        rows.append(f"{LABEL[a]}{'$^\\dagger$' if a.startswith('tk') else ''} & " + " & ".join(cols))
    v = (f"R1a (window-aware beats best fixed = {LABEL[r1['best_fixed']]}): "
         f"\\textbf{{{'confirmed' if r1['R1a_confirmed'] else 'not confirmed'}}}; "
         f"R1b (beats permuted control): \\textbf{{{'confirmed' if r1['R1b_confirmed'] else 'not confirmed'}}}. "
         f"Bold: $|\\Delta| > 2\\sigma = {100*sig2:.1f}$ points and $p_\\mathrm{{Holm}}<0.05$. "
         f"$^\\dagger$Top-$k$ arms run with the preregistered error-feedback design, which counts the server "
         f"residual twice (Amendment~5); their gaps measure that implementation error, are never bold, and are not "
         f"evidence for window-aware scheduling (Table~\\ref{{tab:F2}}).")
    table("tab_R1", "Replication of H1 at 2.4\\,kbps (confirmatory, $n=16$ seeds, deterministic harness). "
          "Accuracy in \\%, mean $\\pm$ s.d.; $\\Delta$ = window-aware $-$ arm, paired Wilcoxon, Holm over 7 arms "
          "per metric ($p_\\mathrm{Holm}$ in parentheses).", "tab:R1",
          "lcccccc", "Arm & acc@7d & $\\Delta$ & AUC & $\\Delta$ & last 24\\,h & $\\Delta$", rows, v, wide=True)


def _conf_row(code, stmt, seeds, t, ok, scale=100):
    if not t or t.get("mean_diff") is None:
        return None
    ci = f"[{scale*t['ci95_lo']:+.1f}, {scale*t['ci95_hi']:+.1f}]" if t.get("ci95_lo") is not None else ""
    hl = (f"{scale*t['hl']:+.1f} [{scale*t['hl_lo']:+.1f}, {scale*t['hl_hi']:+.1f}]"
          if t.get("hl") is not None and t.get("hl_lo") is not None else "--")
    rb = f"{t['rank_biserial']:+.2f}" if t.get("rank_biserial") is not None else "--"
    return (f"{code} & {stmt} & {seeds} & {scale*t['mean_diff']:+.2f} {ci} & {hl} & {rb} & {pfmt(t.get('p_holm'))} "
            f"& {ok}")


def tab_confirm():
    rows = []
    yn = lambda b: "yes" if b else "no"
    r1 = CONF.get("R1", {})
    if "family" in r1:
        rows.append(_conf_row("R1a", f"WA $>$ best fixed ({LABEL[r1['best_fixed']]}), acc@7d", "0--15",
                              r1["family"]["acc_final"][r1["best_fixed"]], yn(r1["R1a_confirmed"])))
        rows.append(_conf_row("R1b", "WA $>$ permuted control, acc@7d", "0--15", r1["family"]["acc_final"]["perm"],
                              yn(r1["R1b_confirmed"])))
    r2 = CONF.get("R2", {})
    for k, lab in (("wa_vs_perm", "RESISC45: WA $>$ permuted (prereg.)"),
                   ("waext_vs_permext", "RESISC45: WA $>$ permuted (Pareto)")):
        t = r2.get("tests", {}).get(k)
        if t:
            rows.append(_conf_row("R2", lab, "0--15", t, yn(r2["R2_confirmed"][k])))
    h5 = CONF.get("H5", {})
    for mt, lab, ok in (("acc_auc_norm", "WA Pareto $>$ WA prereg., AUC (primary)", yn(h5.get("H5_confirmed"))),
                        ("acc_final", "\\quad same, acc@7d (secondary)", "--"),
                        ("acc_last24h", "\\quad same, last 24\\,h (secondary)", "--")):
        rows.append(_conf_row("H5", lab, "5--15", h5.get("tests", {}).get(mt), ok))
    h7 = CONF.get("H7", {}).get("by_ratio", {})
    for u, lab in (("0p125", "1/8"), ("0p25", "1/4"), ("0p5", "1/2"), ("1", "1")):
        d = h7.get(u)
        if d:
            rows.append(_conf_row("H7", f"uplink {lab}: best linear ({d['best_linear'].replace('_', '-')}) $>$ best "
                                  f"QI-KAN ({d['best_qikan'].replace('_', '-')})", "8--15", d["test"],
                                  yn(d["H7_confirmed"])))
    rows = [r for r in rows if r]
    if rows:
        sig2 = r1.get("floor_2sigma", float("nan"))
        table("tab_confirmatory", "Confirmatory tests of the journal extension (preregistration Amendment~4), computed "
              "on the preregistered design. $\\Delta$: mean paired difference in accuracy points (AUC points for the "
              "H5 primary row) with seed-level bootstrap 95\\% CI; HL: Hodges--Lehmann estimate (the estimand of the "
              "signed-rank test) with its exact signed-rank CI ($\\geq$95\\%); $r_\\mathrm{rb}$: matched-pairs "
              "rank-biserial. Two-sided Wilcoxon signed-rank (pairs with zero difference dropped; exact null when "
              "there are no ties), Holm within each test family. A test is confirmed when $\\Delta$ has the predicted "
              "sign, $p_\\mathrm{Holm}<0.05$ and $|r_\\mathrm{rb}|>0.5$; R1a also needs AUC not significantly "
              f"against and $\\Delta > 2\\sigma = {100*sig2:.1f}$ points. H5 and H7 are tested on seeds not seen when "
              "the hypothesis was formed. The server-side error-feedback defect (Amendment~5) affects every arm "
              "with top-$k$ levels; Table~\\ref{tab:A6} gives the same tests under the correct design.",
              "tab:confirm", "llcccccc",
              "Test & Statement & Seeds & $\\Delta$ [95\\% CI] & HL [CI] & $r_\\mathrm{rb}$ & $p_\\mathrm{Holm}$ "
              "& Confirmed", rows, wide=True)


def tab_A6():
    a6 = CONF.get("A6", {})
    fam = a6.get("family", {})
    lab = {"R1b-c": "EuroSAT 2.4\\,kbps: WA $>$ permuted, acc@7d", "R2-c": "RESISC45: WA $>$ permuted, acc@7d",
           "R2x-c": "RESISC45: WA (Pareto) $>$ permuted (prereg.), acc@7d",
           "H5-c": "WA (Pareto) $>$ WA (prereg.), AUC", "H7-c": "uplink 1/4: linear (uncompr.) $>$ best QI-KAN, acc@7d"}
    seeds = {"R1b-c": "0--15", "R2-c": "0--15", "R2x-c": "0--15", "H5-c": "5--15", "H7-c": "8--15"}
    rows = []
    for k in ("R1b-c", "R2-c", "R2x-c", "H5-c", "H7-c"):
        d = fam.get(k)
        if d is None or d.get("verdict") == "PENDING":
            rows.append(f"{k} & {lab[k]} & {seeds[k]} & -- & -- & -- & -- & pending (wave 5)")
            continue
        flag = "$^\\ast$" if d.get("sign_disagreement") else ""
        rows.append(_conf_row(k, lab[k] + flag, seeds[k], d["test"], d["verdict"].lower()))
    table("tab_A6", "Amendment~6: the confirmatory contrasts recomputed under the correct error-feedback design "
          "(client-side EF only; wave~5), one Holm family of five tests, same thresholds as "
          "Table~\\ref{tab:confirm}. Rule fixed before any wave-5 output was seen: keep if the threshold is met, "
          "qualify if the mean difference has the predicted sign but the threshold is not met, withdraw otherwise. "
          "$^\\ast$: the sign differs on another metric (AUC, last 24\\,h or acc@7d).", "tab:A6", "llcccccc",
          "Test & Statement & Seeds & $\\Delta$ [95\\% CI] & HL [CI] & $r_\\mathrm{rb}$ & $p_\\mathrm{Holm}$ "
          "& Verdict", rows, wide=True)


def tab_A7():
    a7 = CONF.get("A7", {})
    if "A7_1" not in a7:
        return
    rows = []
    lab1 = {"R1b-r": "EuroSAT 2.4\\,kbps: WA $>$ permuted, acc@7d", "R2-r": "RESISC45: WA $>$ permuted, acc@7d",
            "H5-r": "WA (Pareto) $>$ WA (prereg.), AUC"}
    reg = {"gssvalbard": "1 station", "gssvalbard+punta_arenas": "2 stations", "r1200": "1.2\\,kbps",
           "u0p125": "uplink 1/8"}

    def row(code, stmt, d):
        if d["verdict"] == "PENDING":
            return f"{code} & {stmt} & 16--31 & -- & -- & -- & -- & pending (wave 6)"
        flag = "$^\\ast$" if d.get("sign_disagreement") else ""
        return _conf_row(code, stmt + flag, "16--31", d["test"], "yes" if d["verdict"] == "CONFIRMED" else "no")

    for k, d in a7["A7_1"].items():
        rows.append(row(k, lab1[k], d))
    rows.append("\\midrule")
    for k, d in a7["A7_2"].items():
        rho, lad = k.split(":")
        rows.append(row("A7-2", f"{reg[rho]}: WA ({'prereg.' if lad == 'wa' else 'Pareto'}) $>$ fixed 4-bit, acc@7d", d))
    table("tab_A7", "Amendment~7: confirmatory tests on fresh seeds 16--31 under the correct error-feedback design "
          "(client-side EF only; wave~6). Top block: replication family (Holm, $m=3$); bottom block: value of "
          "window information in four scarce-contact regimes, window-aware against the strongest uninformed "
          "policy (fixed 4-bit, chosen on seeds 0--15), Holm over $m=8$; a regime counts as showing value when "
          "either ladder is confirmed. Thresholds and columns as in Table~\\ref{tab:confirm}. $^\\ast$: the sign "
          "differs on another metric.", "tab:A7", "llcccccc",
          "Test & Statement & Seeds & $\\Delta$ [95\\% CI] & HL [CI] & $r_\\mathrm{rb}$ & $p_\\mathrm{Holm}$ "
          "& Confirmed", rows, wide=True)


def tab_stability():
    """eic W1: AUC và last-24h cho mọi tương phản mà văn xuôi dựa vào."""
    spec = [("Base (2.4\\,kbps, $K{=}4$)", [("WA (prereg.)", "E3", "wa_r2400"), ("WA (Pareto)", "A1", "r2400_wa_ext"),
                                            ("Fixed 8-bit", "E3", "q8_r2400"), ("Fixed 4-bit", "B1", "r2400_q4")]),
            ("1.2\\,kbps", [("WA (prereg.)", "A1", "r1200_wa"), ("WA (Pareto)", "A1", "r1200_wa_ext"),
                            ("Fixed 4-bit", "A1", "r1200_q4")]),
            ("FedAvg (sync.)", [("WA (prereg.)", "E2", "fedavg_wa"), ("WA (Pareto)", "E2", "fedavg_wa_ext"),
                                ("Fixed 8-bit", "E2", "fedavg_q8")]),
            ("FedProx (sync.)", [("WA (prereg.)", "E2", "fedprox_wa"), ("Fixed 8-bit", "E2", "fedprox_q8")]),
            ("FedBuff $K{=}2$", [("WA (prereg.)", "C2", "K2_wa"), ("WA (Pareto)", "C2", "K2_wa_ext"),
                                 ("Fixed 8-bit", "C2", "K2_q8")]),
            ("FedBuff $K{=}8$", [("WA (prereg.)", "C2", "K8_wa"), ("WA (Pareto)", "C2", "K8_wa_ext"),
                                 ("Fixed 8-bit", "C2", "K8_q8")]),
            ("1 ground station", [("WA (prereg.)", "C1", "gssvalbard_wa"), ("Permuted", "C1", "gssvalbard_perm"),
                                  ("Fixed 8-bit", "C1", "gssvalbard_q8"), ("Fixed 4-bit", "C1", "gssvalbard_q4")]),
            ("Uplink ratio 1/8", [("WA (prereg.)", "B2", "u0p125_wa"), ("Fixed 4-bit", "B2", "u0p125_q4")]),
            ("Horizon 14 days", [("WA (prereg.)", "C4", "wa"), ("Permuted", "C4", "perm"), ("Fixed 8-bit", "C4", "q8"),
                                 ("Fixed 4-bit", "C4", "q4")]),
            ("Heads, 2.4\\,kbps", [("Linear 5.1k, uncompr.", "E5c", "linear_none"),
                                   ("MLP 19.5k, WA (Pareto)", "E5c", "mlp_b19500_wa_ext")])]
    rows = []
    for setting, arms in spec:
        for i, (lab, g, t) in enumerate(arms):
            c = cell(g, t)
            rows.append(f"{setting if i == 0 else ''} & {lab} & {pm(c)} & {pm(c, 'acc_auc_norm')} & "
                        f"{pm(c, 'acc_last24h')}")
        rows.append("\\midrule")
    table("tab_stability", "Exploratory: accuracy at the final time, normalised AUC and mean accuracy of the last "
          "24\\,h (\\%) for the settings the text relies on, $n=16$, preregistered error-feedback design.",
          "tab:stability", "llccc", "Setting & Policy & acc@7d & AUC & last 24\\,h", rows[:-1], wide=True)


# ----------------------------------------------------------------------------- thăm dò

def tab_E3():
    rates = (1200, 2400, 9600, 38400)
    rows = []
    for a in ("wa", "perm", "q8", "tk20", "tk10", "tk5", "tk2", "none"):
        rows.append(f"{LABEL[a]} & " + " & ".join(pm(cell("E3", f"{a}_r{r}")) for r in rates))
    table("tab_E3", "Accuracy at day 7 (\\%) by scheduler and downlink rate (uplink = rate/4), QI-KAN 19.5k, "
          "FedBuff $K{=}4$, Dirichlet 0.5, $n=16$. The 2.4\\,kbps column is confirmatory (Table~\\ref{tab:R1}); "
          "other rates are exploratory. Top-$k$ rows use the preregistered error-feedback design, which counts the "
          "server residual twice (Amendment~5), and measure that error.", "tab:E3", "lcccc",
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
    # chỉ dòng của wave ≤ 5 (seed 0–15); nhóm G (wave 6, seed 16–31) dùng chung cfg_hash
    r = CELLS[(CELLS.cfg_hash == h) & (CELLS.wave <= 5)]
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
    table("tab_B2", "B2: acc@7d (\\%) by uplink/downlink rate ratio (downlink 2.4\\,kbps), $n=16$ (descriptive). "
          "Exploratory except the H7 contrast. "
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
          "(the conference version compared only against top-20\\% 8-bit, whose collapse is the server-side "
          "error-feedback defect of Amendment~5).", "tab:E4", "E4",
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
        for a in ("wa", "wa_ext", "perm", "q8", "q4", "none"):
            if g == "E3":
                c = {"wa_ext": cell("A1", "r2400_wa_ext"), "q4": cell("B1", "r2400_q4")}.get(a) \
                    if a in ("wa_ext", "q4") else cell("E3", f"{a}_r2400")
            else:
                c = cell(g, tag.format(a=a))
            cs.append(pm(c))
        rows.append(f"{lab} & " + " & ".join(cs))
    table("tab_C", "Exploratory robustness checks C1, C2 and C4: accuracy (\\%) at the final simulated time "
          "(day 7; day 14 for the horizon row), 2.4\\,kbps, $n=16$. -- = not run.",
          "tab:C", "lcccccc", "Setting & WA (prereg.) & WA (Pareto) & Permuted & Fixed 8-bit & Fixed 4-bit & No compr.",
          rows, wide=True)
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
          "Exploratory except R2. "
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
    table("tab_E1", "Exploratory E1: centralised accuracy (\\%) of each head family at matched parameter budgets (frozen ResNet-18 features, "
          "30 epochs, selection on validation), $n=16$. Budgets: EuroSAT 19.5k/80k/320k; RESISC45 25k/80k/320k "
          "(linear: 5.1k and 23.1k).", "tab:E1", "llccc", "Dataset & Head & small & 80k & 320k", rows)
    rows = []
    for fam, lab in (("linear", "Linear"), ("mlp", "MLP"), ("kan", "KAN"), ("qikan", "QI-KAN")):
        rows.append(f"{lab} & " + " & ".join(pm(cell("E1b", f"{fam}_lr{lr}"), "test_acc", 2)
                                             for lr in ("0p0003", "0p001", "0p003")))
    table("tab_E1b", "Exploratory E1b: fairness of the negative QI-KAN result. Centralised test accuracy (\\%) at the "
          "19.5k budget for three Adam learning rates, $n=16$.",
          "tab:E1b", "lccc", "Head & lr $3\\cdot10^{-4}$ & $10^{-3}$ & $3\\cdot10^{-3}$", rows)
    rows = []
    for k in (1, 3, 5, 8):
        c = cell("E1b", f"qikan_nf{k}")
        par = "--" if c is None else f"{int(round(c['params_mean'])):,}"
        rows.append(f"{k}{' (default)' if k == 3 else ''} & {par} & {pm(c, 'test_acc', 2)}")
    table("tab_E1c", "Exploratory E1b (continued): QI-KAN with 1--8 Fourier frequencies per edge, width re-matched "
          "to the 19.5k budget, centralised, EuroSAT, $n=16$. Every federated QI-KAN run uses the default "
          "$n_\\mathrm{freq}=3$.", "tab:E1c", "lcc", "$n_\\mathrm{freq}$ & Parameters & Test acc.", rows)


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
    for f in (tab_confirm, tab_A6, tab_A7, tab_R1, tab_E3, tab_A1, tab_A2A3, tab_F, tab_stability, tab_B, tab_E4, tab_E5c,
              tab_C, tab_D, tab_E1, tab_E2, macros):
        try:
            f()
        except Exception as e:
            import traceback
            print(f"[FAIL] {f.__name__}: {type(e).__name__}: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    main()
