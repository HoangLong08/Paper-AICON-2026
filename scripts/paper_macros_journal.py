"""Macro số liệu cho VĂN XUÔI của bản thảo journal (`journal/main.tex`).

    python scripts/paper_macros_journal.py      # -> journal/tables/paper_macros.tex

Mọi con số trong văn xuôi đi qua một macro ở đây (quy tắc của dự án: không gõ số
bằng tay). Nguồn: results/j/stats/{cells.csv, confirmatory.json, determinism.json},
results/j/runs/metrics.csv, results/e0_orbit/{pass_stats,capacity_table}.csv và
codec (`payload_bytes`). Ô chưa có dữ liệu (wave 5/6) in `\\pend{wave N}`.

Quy ước định dạng: accuracy/AUC theo điểm %, 1 chữ số thập phân; hiệu có dấu
(+ / \\ensuremath{-}); CI "[lo, hi]"; p theo kiểu bảng. Tên macro: chữ cái, chữ số
được đổi thành chữ (`safe`).
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.compress.codec import LEVEL_BY_NAME, ErrorFeedback, payload_bytes  # noqa: E402

J = Path(os.environ.get("P5_J", ROOT / "results" / "j"))
TAB = Path(os.environ.get("P5_TAB", ROOT / "journal" / "tables"))
E0 = ROOT / "results" / "e0_orbit"

_spec = importlib.util.spec_from_file_location("rsj", ROOT / "scripts" / "run_stats_journal.py")
rsj = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rsj)

CELLS = pd.read_csv(J / "stats" / "cells.csv")
CONF = json.loads((J / "stats" / "confirmatory.json").read_text(encoding="utf-8"))
DET = json.loads((J / "stats" / "determinism.json").read_text(encoding="utf-8"))
MET = pd.read_csv(J / "runs" / "metrics.csv")
CX = rsj.Cells(MET)
S16 = list(range(16))
WORDS = "Zero One Two Three Four Five Six Seven Eight Nine".split()
M: dict[str, str] = {}


def safe(k: str) -> str:
    return "".join(WORDS[int(ch)] if ch.isdigit() else ch for ch in k)


def pend(wave: int) -> str:
    return f"\\pend{{wave {wave}}}"


def num(x: float, d: int = 1, sign: bool = False) -> str:
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.replace("-", "\\ensuremath{-}")


def thou(n: float) -> str:
    return f"{int(round(n)):,}".replace(",", "{,}")


def pfmt(p) -> str:
    if p is None or not np.isfinite(p):
        return "--"
    if p < 1e-3:
        m, e = f"{p:.1e}".split("e")
        return f"\\ensuremath{{{m}\\times10^{{{int(e)}}}}}"
    return f"{p:.3f}"


def cellrow(g: str, t: str, wave_max: int | None = None):
    r = CELLS[(CELLS.group == g) & (CELLS.tag == t)]
    if wave_max is not None:
        r = r[r.wave <= wave_max]
    return None if not len(r) or r.iloc[0].n == 0 else r.iloc[0]


def A(name: str, g: str, t: str, metric: str = "acc_final", stat: str = "mean", wave: int = 5, d: int = 1):
    """Giá trị một cell (mean hoặc std) theo điểm %."""
    c = cellrow(g, t)
    v = None if c is None else c.get(f"{metric}_{stat}")
    M[name] = pend(wave) if v is None or not np.isfinite(v) else num(100 * v, d)


def RNG(name: str, items: list[tuple[str, str]], metric: str = "acc_final"):
    """Khoảng min–max của mean qua nhiều cell: macro <name>Lo, <name>Hi."""
    vals = [100 * c[f"{metric}_mean"] for g, t in items if (c := cellrow(g, t)) is not None]
    if vals:
        M[name + "Lo"], M[name + "Hi"] = num(min(vals)), num(max(vals))


def _h(g: str, t: str) -> str:
    return CX.h(g, t)


def T(prefix: str, t: dict | None, wave: int = 5, scale: float = 100.0, d: int = 1):
    """Một kiểm định đã tính: Δ, CI bootstrap, HL [CI], p_Holm, r_rb."""
    if not t or t.get("mean_diff") is None or not np.isfinite(t.get("mean_diff", np.nan)):
        for k in ("D", "Mag", "CI", "P", "R", "HL", "HLCI"):
            M[prefix + k] = pend(wave)
        return
    M[prefix + "D"] = num(scale * t["mean_diff"], d, sign=True)
    M[prefix + "Mag"] = num(abs(scale * t["mean_diff"]), d)  # độ lớn không dấu, dùng sau "costs/trails/lowers by"
    if t.get("ci95_lo") is not None:
        M[prefix + "CI"] = f"[{num(scale * t['ci95_lo'], d, True)}, {num(scale * t['ci95_hi'], d, True)}]"
    if t.get("hl") is not None and t.get("hl_lo") is not None:
        M[prefix + "HL"] = num(scale * t["hl"], d, True)
        M[prefix + "HLCI"] = f"[{num(scale * t['hl_lo'], d, True)}, {num(scale * t['hl_hi'], d, True)}]"
    if "p_holm" in t:
        M[prefix + "P"] = pfmt(t["p_holm"])
    M[prefix + "Praw"] = pfmt(t.get("p_raw"))
    if t.get("rank_biserial") is not None:
        M[prefix + "R"] = num(t["rank_biserial"], 2, True)


def P(prefix: str, g: str, ref: str, oth: str, metric: str = "acc_final", seeds=S16, wave: int = 5):
    """Tương phản ghép cặp thăm dò (không hiệu chỉnh), tính lại từ metrics.csv theo seed."""
    try:
        t = CX.pair(_h(g, ref), _h(g, oth), metric, seeds)
    except KeyError:
        t = None
    if t is None or t.get("n", 0) < 2:
        T(prefix, None, wave)
        return
    t = dict(t)
    T(prefix, t, wave)


def share_levels(g: str, t: str, col: str) -> dict[str, float]:
    h = _h(g, t)
    tot: dict[str, float] = {}
    for js in MET[(MET.cfg_hash == h) & (MET.seed.isin(S16))][col].dropna():
        for k, v in json.loads(js).items():
            tot[k] = tot.get(k, 0) + v
    s = sum(tot.values())
    return {k: v / s for k, v in tot.items()} if s else {}


def replica_error(level_name: str, server_ef: bool, rounds: int = 40) -> float:
    """Như tests/test_journal.py::_uplink_replica_error (bước UP của sim.py)."""
    torch.manual_seed(0)
    n = 20_000
    lv = LEVEL_BY_NAME[level_name]
    g, view, ef = torch.randn(n), torch.zeros(n), ErrorFeedback(n, enabled=server_ef)
    for _ in range(rounds):
        g = g + 0.05 * torch.randn(n)
        view = view + ef.compress(g - view, lv)
    return float((g - view).norm() / g.norm())


def build() -> None:
    # ---------------------------------------------------------------- hình học, liên kết, payload
    pas = pd.read_csv(E0 / "pass_stats.csv").set_index("constellation")
    cap = pd.read_csv(E0 / "capacity_table.csv").set_index("rate_down_bps")
    M["nPassPlanet"] = thou(pas.loc["planet", "n_pass"])
    M["nPassWalker"] = thou(pas.loc["walker", "n_pass"])
    M["passMedianPlanet"] = f"{pas.loc['planet', 'duration_median_s']:.0f}"
    M["passMedianWalker"] = f"{pas.loc['walker', 'duration_median_s']:.0f}"
    M["gapMedianPlanetMin"] = f"{pas.loc['planet', 'gap_median_s'] / 60:.0f}"
    M["contactFracPlanet"] = num(100 * pas.loc["planet", "contact_fraction"])
    M["passPerSatDay"] = f"{pas.loc['planet', 'pass_per_sat_per_day']:.0f}"
    M["capDownMedianKiB"] = num(cap.loc[2400, "cap_down_median_B"] / 1024)
    M["capUpMedianKiB"] = num(cap.loc[2400, "cap_up_median_B"] / 1024)
    M["capUpMedianKiBLow"] = num(cap.loc[1200, "cap_up_median_B"] / 1024)
    M["capUpMedianKiBEighth"] = num(cap.loc[2400, "cap_up_median_B"] / 2 / 1024)

    def params_of(group, tag):
        r = MET[MET.cfg_hash == _h(group, tag)]
        return int(r.n_params.iloc[0])

    n_qk = params_of("E3", "wa_r2400")
    n_lin = params_of("E5c", "linear_none")
    n_mlp = params_of("E5c", "mlp_b19500_none")
    n_lin_r = params_of("D", "linear_none")
    n_qk_r = params_of("D", "qikan_wa")
    kb = lambda lv, n: num(payload_bytes(LEVEL_BY_NAME[lv], n) / 1000)
    M["paramsQikan"], M["paramsLinear"], M["paramsMlp"] = thou(n_qk), thou(n_lin), thou(n_mlp)
    M["paramsLinearResisc"], M["paramsQikanResisc"] = thou(n_lin_r), thou(n_qk_r)
    M["payloadQikanKB"], M["payloadQikanQEightKB"] = kb("none", n_qk), kb("q8", n_qk)
    M["payloadQikanQFourKB"], M["payloadQikanTkTwentyKB"] = kb("q4", n_qk), kb("topk20_q8", n_qk)
    M["payloadQikanTkTwoKB"] = kb("topk2_q4", n_qk)
    M["payloadLinearKB"], M["payloadMlpKB"] = kb("none", n_lin), kb("none", n_mlp)
    M["payloadLinearResiscKB"] = kb("none", n_lin_r)
    M["headerBytes"] = "12"

    # ---------------------------------------------------------------- chiến dịch, tất định
    # nRunsMain: số job DUY NHẤT của chiến dịch chính (wave 1–4; shard m1 đóng gói lại nên có job trùng)
    # nRunsAll: số dòng kết quả đã gộp (gồm job chạy hai lần và wave 5/6 khi đã về)
    M["nRunsMain"] = thou(len({j for k, s in rsj.PLAN["shards"].items() if not k.startswith(("w0", "w5", "w6"))
                               for j in s["jobs"]}))
    M["nRunsAll"] = thou(sum(DET["runs_per_cpu"].values()))
    M["nConfigs"] = thou(len({c["cfg_hash"] for g in rsj.PLAN["groups"].values() for c in g["cells"]
                              if g.get("wave", 1) <= 4}))
    M["nRunsWaveFive"] = thou(sum(len(s["jobs"]) for k, s in rsj.PLAN["shards"].items() if k.startswith("w5")))
    M["nRunsWaveSix"] = thou(sum(len(s["jobs"]) for k, s in rsj.PLAN["shards"].items() if k.startswith("w6")))
    M["nDupJobs"] = str(DET["n_duplicated_jobs"])
    M["nMismatch"] = str(DET["n_mismatch"])
    M["cpuModel"] = DET["cpu_models"][0].replace("(R)", "").replace("CPU @ ", "CPU at ").replace("  ", " ").replace("GHz", "~GHz")
    M["torchVersion"] = str(MET.fp_torch.dropna().iloc[0]).replace("+cpu", "")
    M["cpuHours"] = thou(MET.wall_s.sum() / 3600)
    M["nSeeds"] = "16"
    M["nBoot"] = thou(rsj.N_BOOT)

    # ---------------------------------------------------------------- R1 (thiết kế prereg)
    r1 = CONF["R1"]
    M["sigmaWa"] = num(100 * r1["sigma_wa_acc_final"], 2)
    M["floorTwoSigma"] = num(100 * r1["floor_2sigma"], 1)
    fam = r1["family"]
    for arm, pre in (("q8", "rOneA"), ("perm", "rOneB"), ("none", "rOneNone"), ("tk20", "rOneTkTwenty"),
                     ("tk2", "rOneTkTwo")):
        T(pre + "acc", fam["acc_final"][arm])
        T(pre + "auc", fam["acc_auc_norm"][arm])
        T(pre + "last", fam["acc_last24h"][arm])
    A("accWa", "E3", "wa_r2400")
    A("sdWa", "E3", "wa_r2400", stat="std")
    A("aucWa", "E3", "wa_r2400", "acc_auc_norm")
    A("lastWa", "E3", "wa_r2400", "acc_last24h")
    A("accQEight", "E3", "q8_r2400")
    A("aucQEight", "E3", "q8_r2400", "acc_auc_norm")
    A("accPerm", "E3", "perm_r2400")
    A("accNoneTwoFour", "E3", "none_r2400")
    A("accOracle", "E3", "oracle_r2400")
    A("accTkTwentyBoth", "E3", "tk20_r2400")
    A("accQFour", "B1", "r2400_q4")
    A("aucQFour", "B1", "r2400_q4", "acc_auc_norm")
    A("lastQFour", "B1", "r2400_q4", "acc_last24h")
    A("accWaExt", "A1", "r2400_wa_ext")
    A("aucWaExt", "A1", "r2400_wa_ext", "acc_auc_norm")
    A("lastWaExt", "A1", "r2400_wa_ext", "acc_last24h")
    P("waExtVsQFour", "A1", "r2400_wa_ext", "r2400_q4")
    P("waExtVsQFourAuc", "A1", "r2400_wa_ext", "r2400_q4", "acc_auc_norm")
    P("waVsQFour", "A1", "r2400_wa", "r2400_q4")
    RNG("accThreeEight", [("E3", f"{a}_r38400") for a in ("wa", "perm", "q8", "none")])

    # ---------------------------------------------------------------- R2
    r2 = CONF["R2"]["tests"]
    T("rTwo", r2["wa_vs_perm"])
    T("rTwoX", r2["waext_vs_permext"])
    for k, t in (("accResWa", "qikan_wa"), ("accResPerm", "qikan_perm"), ("accResWaExt", "qikan_wa_ext"),
                 ("accResPermExt", "qikan_perm_ext"), ("accResQFour", "qikan_q4"), ("accResQEight", "qikan_q8"),
                 ("accResNone", "qikan_none"), ("accResLinNone", "linear_none"), ("accResLinQFour", "linear_q4"),
                 ("accResLinWaExt", "linear_wa_ext"), ("accResMlpNone", "mlp_none"), ("accResMlpQFour", "mlp_q4"),
                 ("accResMlpWaExt", "mlp_wa_ext")):
        A(k, "D", t)
    A("accResLinNoneNineSix", "D", "r9600_linear_none")

    # ---------------------------------------------------------------- H5
    h5 = CONF["H5"]["tests"]
    T("hFiveAuc", h5["acc_auc_norm"])
    T("hFiveAcc", h5["acc_final"])
    T("hFiveLast", h5["acc_last24h"])
    mins = MET[(MET.cfg_hash == _h("A1", "r2400_wa_ext")) & MET.seed.isin(S16)].acc_final
    M["minWaExtSeed"] = num(100 * mins.min())

    # ---------------------------------------------------------------- H7
    for u, pre in (("0p125", "hSevenEighth"), ("0p25", "hSevenQuarter"), ("0p5", "hSevenHalf"), ("1", "hSevenOne")):
        d = CONF["H7"]["by_ratio"][u]
        T(pre, d["test"])
        M[pre + "Lin"] = num(100 * d["mean16_linear"])
        M[pre + "Qk"] = num(100 * d["mean16_qikan"])
    A("accLinNoneEighth", "B2", "u0p125_linear_none")

    # ---------------------------------------------------------------- EF (A3) và phép thử bản sao
    for ef in ("both", "client", "server", "none"):
        for a in ("wa", "wa_ext", "q8", "tk20", "tk5"):
            t = f"ef{ef}_{a}"
            if cellrow("A3", t) is None:
                continue
            key = ef.capitalize() + {"wa": "Wa", "wa_ext": "WaExt", "q8": "QEight", "tk20": "TkTwenty",
                                     "tk5": "TkFive"}[a]
            A("accEf" + key, "A3", t)
            A("aucEf" + key, "A3", t, "acc_auc_norm")
            A("lastEf" + key, "A3", t, "acc_last24h")
            A("sdEf" + key, "A3", t, stat="std")
    # Lỗi EF thổi phồng nhánh WA bao nhiêu: EF hai phía − EF client, ghép cặp theo seed 0–15.
    P("efInflate", "A3", "efboth_wa", "efclient_wa")
    P("efInflateAuc", "A3", "efboth_wa", "efclient_wa", "acc_auc_norm")
    t = CX.pair(_h("A3", "efboth_wa"), _h("A3", "efclient_wa"), "acc_final", S16)
    M["efInflateWa"] = num(100 * abs(t["mean_diff"]))
    for lv, k in (("topk20_q8", "TkTwenty"), ("topk5_q4", "TkFive"), ("q8", "QEight")):
        M["replica" + k + "EF"] = num(replica_error(lv, True), 3 if lv == "q8" else 0)
        M["replica" + k + "NoEF"] = num(replica_error(lv, False), 3)
    M["replicaRounds"] = "40"
    up = share_levels("E3", "wa_r2400", "level_hist_up")
    M["shareTopkUpWa"] = f"{100 * sum(v for k, v in up.items() if k.startswith('topk')):.0f}"
    M["shareQEightUpWa"] = f"{100 * up.get('q8', 0):.0f}"
    M["shareTkTwentyUpWa"] = f"{100 * up.get('topk20_q8', 0):.0f}"
    upx = share_levels("A1", "r2400_wa_ext", "level_hist_up")
    M["shareQFourUpWaExt"] = f"{100 * upx.get('q4', 0):.0f}"
    dn = share_levels("E3", "wa_r2400", "level_hist_down")
    M["shareNoneDownWa"] = f"{100 * dn.get('none', 0):.0f}"
    M["shareQEightDownWa"] = f"{100 * dn.get('q8', 0):.0f}"
    lo = share_levels("A1", "r1200_wa", "level_hist_up")
    M["shareTopkUpWaLow"] = f"{100 * sum(v for k, v in lo.items() if k.startswith('topk')):.0f}"
    A("upOkQFourLow", "A1", "r1200_q4", "up_ok_frac", d=0)
    A("upOkQEightLow", "A1", "r1200_q8", "up_ok_frac", d=0)

    # ---------------------------------------------------------------- F1/F2 (wave 5), A6, A7
    FC = (("wa", "Wa"), ("wa_ext", "WaExt"), ("perm", "Perm"), ("q8", "QEight"), ("q4", "QFour"),
          ("tk20", "TkTwenty"), ("tk5", "TkFive"))
    for a, k in FC:
        for pre, t in (("", f"r2400_efclient_{a}"), ("Low", f"r1200_efclient_{a}"), ("High", f"r9600_efclient_{a}"),
                       ("One", f"gssvalbard_efclient_{a}")):
            if cellrow("F1", t) is None:
                continue
            A(f"accFc{pre}{k}", "F1", t)
            A(f"aucFc{pre}{k}", "F1", t, "acc_auc_norm")
            A(f"sdFc{pre}{k}", "F1", t, stat="std")
    for a, k in (("wa_ext", "WaExt"), ("tk20", "TkTwenty"), ("tk5", "TkFive")):  # không EF ở cả hai phía
        for pre, r in (("", 2400), ("Low", 1200), ("High", 9600)):
            A(f"accFn{pre}{k}", "F1", f"r{r}_efnone_{a}")
    # Tương phản thăm dò dưới client EF, seed 0–15 (không hiệu chỉnh)
    for pre, r in (("fc", "r2400"), ("fcLow", "r1200"), ("fcOne", "gssvalbard")):
        for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("tk20", "TkTwenty"), ("tk5", "TkFive"), ("perm", "Perm")):
            if cellrow("F1", f"{r}_efclient_{a}") is None:
                continue
            P(f"{pre}{k}VsQFour", "F1", f"{r}_efclient_{a}", f"{r}_efclient_q4")
            P(f"{pre}{k}VsQFourAuc", "F1", f"{r}_efclient_{a}", f"{r}_efclient_q4", "acc_auc_norm")
    P("fcWaVsQEight", "F1", "r2400_efclient_wa", "r2400_efclient_q8")
    P("fcWaVsQEightAuc", "F1", "r2400_efclient_wa", "r2400_efclient_q8", "acc_auc_norm")
    P("fcLowPermVsWa", "F1", "r1200_efclient_perm", "r1200_efclient_wa")
    for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("perm", "Perm"), ("q8", "QEight"), ("q4", "QFour"),
                 ("tk20", "TkTwenty")):
        A("accResFc" + k, "F2", f"qikan_efclient_{a}")
        A("aucResFc" + k, "F2", f"qikan_efclient_{a}", "acc_auc_norm")
    for a, k in (("wa_ext", "WaExt"), ("q4", "QFour"), ("tk20", "TkTwenty")):
        A("accResFcLin" + k, "F2", f"linear_efclient_{a}")
    a6 = CONF.get("A6", {}).get("family", {})
    for code, pre in (("R1b-c", "aSixROneB"), ("R2-c", "aSixRTwo"), ("R2x-c", "aSixRTwoX"), ("H5-c", "aSixHFive"),
                      ("H7-c", "aSixHSeven")):
        d = a6.get(code)
        ok = d is not None and d.get("verdict") not in (None, "PENDING")
        T(pre, d["test"] if ok else None, 5)
        M[pre + "Verdict"] = d["verdict"].lower() if ok else pend(5)
        for m, mk in (("acc_final", "Acc"), ("acc_auc_norm", "Auc"), ("acc_last24h", "Last")):
            om = (d or {}).get("other_metrics", {}).get(m) if ok else None
            if om is not None:
                T(pre + mk, {k: v for k, v in om.items() if k != "p_holm"}, 5)
    a7 = CONF.get("A7", {})
    for code, pre in (("R1b-r", "aSevROneB"), ("R2-r", "aSevRTwo"), ("H5-r", "aSevHFive")):
        d = a7.get("A7_1", {}).get(code)
        ok = d is not None and d.get("verdict") != "PENDING"
        T(pre, d["test"] if ok else None, 6)
        M[pre + "Verdict"] = (d["verdict"].lower().replace("_", " ") if ok else pend(6))
        for m, mk in (("acc_final", "Acc"), ("acc_auc_norm", "Auc"), ("acc_last24h", "Last")):
            om = (d or {}).get("other_metrics", {}).get(m) if ok else None
            if om is not None:
                T(pre + mk, {k: v for k, v in om.items() if k != "p_holm"}, 6)
    for rho, k in (("gssvalbard", "One"), ("gssvalbard+punta_arenas", "Two"), ("r1200", "Low"),
                   ("u0p125", "Eighth")):
        for lad, lk in (("wa", "Pre"), ("wa_ext", "Par")):
            d = a7.get("A7_2", {}).get(f"{rho}:{lad}")
            ok = d is not None and d.get("verdict") != "PENDING"
            T("aSevReg" + k + lk, d["test"] if ok else None, 6)
            om = (d or {}).get("other_metrics", {}).get("acc_auc_norm") if ok else None
            if om is not None:
                T("aSevReg" + k + lk + "Auc", {kk: v for kk, v in om.items() if kk != "p_holm"}, 6)
        v = a7.get("regime_verdict", {}).get(rho, "PENDING")
        M["aSevReg" + k + "Verdict"] = pend(6) if v == "PENDING" else v.lower().replace("_", " ")

    # ---------------------------------------------------------------- A1, A2 (cơ chế)
    for r, rk in ((2400, "TwoFour"), (1200, "OneTwo")):
        for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("wa_dense", "Dense"), ("wa_skip4", "SkipFour"),
                     ("wa_skip8", "SkipEight"), ("q4", "QFour"), ("q8", "QEight"), ("q2", "QTwo"), ("perm", "Perm")):
            A(f"accA{k}{rk}", "A1", f"r{r}_{a}")
            A(f"aucA{k}{rk}", "A1", f"r{r}_{a}", "acc_auc_norm")
    P("lowWaVsQFour", "A1", "r1200_wa", "r1200_q4")
    P("lowWaVsQFourAuc", "A1", "r1200_wa", "r1200_q4", "acc_auc_norm")
    for t, k in (("q8_down_wa_up", "UpOnly"), ("wa_down_q8_up", "DownOnly")):
        A("accA" + k, "A2", t)
        A("aucA" + k, "A2", t, "acc_auc_norm")

    # ---------------------------------------------------------------- B1–B3 (chế độ liên kết)
    for r, rk in ((1200, "OneTwo"), (1800, "OneEight"), (2400, "TwoFour"), (9600, "NineSix")):
        for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("q4", "QFour"), ("q8", "QEight"), ("none", "None")):
            A(f"accB{k}{rk}", "B1", f"r{r}_{a}")
    RNG("accBHigh", [("B1", f"r{r}_{a}") for r in (3600, 4800, 9600) for a in ("wa", "wa_ext", "q8", "q4")])
    for u, uk in (("0p125", "Eighth"), ("0p5", "Half"), ("1", "One")):
        for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("q4", "QFour"), ("q8", "QEight"), ("none", "None")):
            A(f"accU{k}{uk}", "B2", f"u{u}_{a}")
    P("eighthWaVsQFour", "B2", "u0p125_wa", "u0p125_q4")
    P("eighthWaVsQFourAuc", "B2", "u0p125_wa", "u0p125_q4", "acc_auc_norm")
    RNG("accUWide", [("B2", f"u{u}_{a}") for u in ("0p5", "1") for a in ("wa", "wa_ext", "q8", "q4")])
    A("accBLinNoneOneTwo", "B3", "r1200_linear_none")
    RNG("accBLinNoneHigh", [("B3", f"r{r}_linear_none") for r in (1800, 2400, 3600, 4800, 9600)])
    A("accBMlpNoneOneTwo", "B3", "r1200_mlp_none")
    RNG("accBMlpNoneMid", [("B3", f"r{r}_mlp_none") for r in (1800, 2400, 3600, 4800)])
    A("accBMlpNoneNineSix", "B3", "r9600_mlp_none")
    RNG("accBMlpWaExt", [("B3", f"r{r}_mlp_wa_ext") for r in (1200, 1800, 2400, 3600, 4800, 9600)])

    # ---------------------------------------------------------------- C1–C4, E2, E4 (độ vững)
    RNG("accCWalker", [("C1", f"Pwalker_{a}") for a in ("wa", "wa_ext", "perm", "q8", "q4")])
    for gs, gk in (("gssvalbard", "One"), ("gssvalbard+punta_arenas", "Two")):
        for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("perm", "Perm"), ("q4", "QFour"), ("q8", "QEight")):
            A(f"accGs{gk}{k}", "C1", f"{gs}_{a}")
            A(f"aucGs{gk}{k}", "C1", f"{gs}_{a}", "acc_auc_norm")
        P(f"c{gk}WaVsQFour", "C1", f"{gs}_wa", f"{gs}_q4")
        P(f"c{gk}WaVsQEight", "C1", f"{gs}_wa", f"{gs}_q8")
        P(f"c{gk}WaVsPerm", "C1", f"{gs}_wa", f"{gs}_perm")
    RNG("aucCScarce", [("C1", f"{gs}_{a}") for gs in ("gssvalbard", "gssvalbard+punta_arenas")
                       for a in ("wa", "wa_ext", "perm", "q8", "q4")], "acc_auc_norm")
    for k_, kk in (("K2", "Two"), ("K8", "Eight"), ("swnone", "NoSw")):
        for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("q8", "QEight")):
            A(f"accK{kk}{k}", "C2", f"{k_}_{a}")
            A(f"aucK{kk}{k}", "C2", f"{k_}_{a}", "acc_auc_norm")
    RNG("accCThreeWa", [("C3", f"wa_m{m}_n{s}") for m in ("0", "0p1", "0p2") for s in (0, 15, 30, 60)])
    P("marginTwenty", "C3", "wa_m0p2_n0", "wa_m0_n0")
    P("marginTwentyAuc", "C3", "wa_m0p2_n0", "wa_m0_n0", "acc_auc_norm")
    for a, k in (("wa", "Wa"), ("wa_ext", "WaExt"), ("perm", "Perm"), ("q8", "QEight"), ("q4", "QFour")):
        A("accCFour" + k, "C4", a)
        A("aucCFour" + k, "C4", a, "acc_auc_norm")
    RNG("accEAsync", [("E2", f"{al}_{a}") for al in ("fedavg", "fedprox") for a in ("wa", "wa_ext", "q8")])
    RNG("aucEAsync", [("E2", f"{al}_{a}") for al in ("fedavg", "fedprox") for a in ("wa", "wa_ext", "q8")],
        "acc_auc_norm")
    A("accEFourWaExtSkew", "E4", "a0p1_wa_ext")
    A("accEFourWaExtIid", "E4", "ainf_wa_ext")
    A("accEFourWaSkew", "E4", "a0p1_wa")
    A("accEFourQEightSkew", "E4", "a0p1_q8")
    A("accEFourWaGeo", "E4", "geo_wa")
    P("skewWaVsQEight", "E4", "a0p1_wa", "a0p1_q8")
    jsd = MET[(MET.cfg_hash == _h("E4", "geo_wa"))].part_jsd_mean
    M["jsdGeo"] = f"{jsd.iloc[0]:.2f}" if len(jsd) else "--"

    # ---------------------------------------------------------------- E5c, D (model-fits-window)
    for fam_, b, k in (("linear", None, "Lin"), ("mlp", 19500, "Mlp"), ("kan", 19500, "Kan"), ("qikan", 19500, "Qk"),
                       ("mlp", 80000, "MlpBig"), ("kan", 80000, "KanBig"), ("qikan", 80000, "QkBig")):
        for a, ak in (("none", "None"), ("wa", "Wa"), ("wa_ext", "WaExt")):
            t = f"{fam_}_{a}" if b is None else f"{fam_}_b{b}_{a}"
            A(f"accH{k}{ak}", "E5c", t)
    A("aucHLinNone", "E5c", "linear_none", "acc_auc_norm")
    A("aucHMlpWaExt", "E5c", "mlp_b19500_wa_ext", "acc_auc_norm")
    try:
        t = CX.pair(_h("E5c", "mlp_b19500_wa_ext"), _h("E5c", "linear_none"), "acc_final", S16)
        T("mlpVsLin", t)
        t = CX.pair(_h("E5c", "mlp_b19500_wa_ext"), _h("E5c", "linear_none"), "acc_auc_norm", S16)
        T("mlpVsLinAuc", t)
    except KeyError:
        pass

    # ---------------------------------------------------------------- E1, E1b (họ head, tập trung)
    for g, ds, small in (("E1", "Eu", 19500), ("D-E1", "Res", 25000)):
        A(f"cen{ds}Lin", g, "linear", "test_acc")
        for fam_, k in (("mlp", "Mlp"), ("kan", "Kan"), ("qikan", "Qk")):
            for b, bk in ((small, "Small"), (80000, "Mid"), (320000, "Big")):
                A(f"cen{ds}{k}{bk}", g, f"{fam_}_b{b}", "test_acc")
    for k in (1, 3, 5, 8):
        A(f"cenNf{k}", "E1b", f"qikan_nf{k}", "test_acc")
    for fam_, k in (("linear", "Lin"), ("mlp", "Mlp"), ("kan", "Kan"), ("qikan", "Qk")):
        vals = [100 * c["test_acc_mean"] for lr in ("0p0003", "0p001", "0p003")
                if (c := cellrow("E1b", f"{fam_}_lr{lr}")) is not None]
        if vals:
            M[f"cenLrBest{k}"] = num(max(vals))


def main() -> None:
    build()
    L = ["% SINH TỰ ĐỘNG bởi scripts/paper_macros_journal.py — không sửa tay",
         "\\providecommand{\\pend}[1]{\\textcolor{red}{[#1]}}"]
    L += [f"\\newcommand{{\\{safe(k)}}}{{{v}}}" for k, v in sorted(M.items())]
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / "paper_macros.tex").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    n_pend = sum("\\pend" in v for v in M.values())
    print(f"[mac ] paper_macros: {len(M)} macro ({n_pend} pending)")


if __name__ == "__main__":
    main()
