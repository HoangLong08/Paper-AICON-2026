"""Thống kê bản journal (preregistration Amendment 4) — theo CELL (cfg_hash), không theo tên scheduler.

    python scripts/run_stats_journal.py

Đầu vào: results/j/runs/{metrics.csv, curves.csv.gz} (scripts/merge_journal.py) + configs/journal/_plan.json.
Đầu ra results/j/stats/:
  cells.csv            một dòng / (group, tag): n, mean/std/CI95 của mọi chỉ số + tham số cell
  confirmatory.json    R1, R2, H5, H7 — đúng family/ngưỡng/seed của Amendment 4 + phán quyết máy
  paired_explore.csv   THĂM DÒ: Δ ghép cặp so với tham chiếu trong từng tầng của từng nhóm
  determinism.json     canary + job trùng: có trùng sha không, CPU nào
Đơn vị: accuracy dạng tỉ lệ [0, 1] (bảng/hình tự đổi sang %).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.eval.stats import holm, paired_test  # noqa: E402
from src.manifest import write_manifest  # noqa: E402

J = Path(os.environ.get("P5_J", ROOT / "results" / "j"))   # P5_J: thư mục journal thay thế (fixture dev)
RUNS = J / "runs"
OUT = J / "stats"
PLAN = json.loads((ROOT / "configs" / "journal" / "_plan.json").read_text(encoding="utf-8"))
N_BOOT = 2000
FL_METRICS = ["acc_final", "acc_auc_norm", "acc_last24h", "acc_3d", "acc_peak", "acc_drop_from_peak",
              "f1_final", "mb_total", "versions", "down_ok_frac", "up_ok_frac", "staleness_mean"]
CEN_METRICS = ["test_acc", "val_acc", "test_f1", "params"]
THR_P, THR_R = 0.05, 0.5


# ----------------------------------------------------------------------------- nạp

def load() -> pd.DataFrame:
    m = pd.read_csv(RUNS / "metrics.csv")
    if "synthetic" in m and m.synthetic.astype(str).str.lower().eq("true").any():
        raise SystemExit("[stats] có run synthetic trong results/j — không phải kết quả")
    cv_path = RUNS / "curves.csv.gz"
    if cv_path.exists():
        cv = pd.read_csv(cv_path)
        g = cv.groupby("rid")
        tmax = g.t_h.transform("max")
        last = cv[cv.t_h >= tmax - 24].groupby("rid").acc.mean().rename("acc_last24h")
        peak = g.acc.max().rename("acc_peak")
        fin = g.acc.last().rename("acc_end")
        d = pd.concat([last, peak, fin], axis=1)
        d["acc_drop_from_peak"] = d.acc_peak - d.acc_end
        m = m.merge(d.drop(columns="acc_end"), left_on="rid", right_index=True, how="left")
    if "bytes_down" in m:
        m["mb_total"] = (m.bytes_down.fillna(0) + m.bytes_up.fillna(0)) / 1e6
        m["down_ok_frac"] = m.down_ok / m.down_try.where(m.down_try > 0)
        m["up_ok_frac"] = m.up_ok / m.up_try.where(m.up_try > 0)
    return m


def cell_table(m: pd.DataFrame) -> pd.DataFrame:
    by = {h: d.set_index("seed") for h, d in m.groupby("cfg_hash")}
    rows = []
    for g, gd in PLAN["groups"].items():
        for c in gd["cells"]:
            d = by.get(c["cfg_hash"])
            run = PLAN["cfgs"][c["cfg_hash"]]
            base = {"group": g, "wave": gd["wave"], "tag": c["tag"], "cfg_hash": c["cfg_hash"],
                    "n_expected": len(c["seeds"]),
                    **{f"p_{k}": (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in c["params"].items()},
                    **{f"cfg_{k}": (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in run.items()}}
            if d is None:
                rows.append({**base, "n": 0})
                continue
            d = d.loc[[s for s in c["seeds"] if s in d.index]]
            base["n"] = len(d)
            for k in (CEN_METRICS if run["kind"] == "central" else FL_METRICS):
                if k not in d:
                    continue
                v = d[k].to_numpy(dtype=float)
                v = v[np.isfinite(v)]
                if not len(v):
                    continue
                lo, hi = boot_ci_mean(v)
                base.update({f"{k}_mean": v.mean(), f"{k}_std": v.std(ddof=1) if len(v) > 1 else np.nan,
                             f"{k}_lo": lo, f"{k}_hi": hi, f"{k}_min": v.min(), f"{k}_max": v.max()})
            rows.append(base)
    return pd.DataFrame(rows)


def boot_ci_mean(v: np.ndarray, seed: int = 0) -> tuple[float, float]:
    v = np.asarray(v, dtype=float)
    if len(v) < 2:
        return float("nan"), float("nan")
    idx = np.random.default_rng(seed).integers(0, len(v), (N_BOOT, len(v)))
    b = v[idx].mean(1)
    return float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


# ----------------------------------------------------------------------------- cặp

class Cells:
    def __init__(self, m: pd.DataFrame):
        self.v = {h: d.set_index("seed") for h, d in m.groupby("cfg_hash")}

    def h(self, group: str, tag: str) -> str:
        for c in PLAN["groups"][group]["cells"]:
            if c["tag"] == tag:
                return c["cfg_hash"]
        raise KeyError(f"{group}/{tag}")

    def series(self, h: str, metric: str, seeds=None) -> pd.Series:
        d = self.v.get(h)
        if d is None or metric not in d:
            return pd.Series(dtype=float)
        s = d[metric].astype(float)
        return s if seeds is None else s[s.index.isin(seeds)]

    def pair(self, h_ref: str, h_oth: str, metric: str, seeds=None) -> dict:
        a, b = self.series(h_ref, metric, seeds), self.series(h_oth, metric, seeds)
        both = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
        if len(both) < 2:
            return {"n": len(both), "mean_diff": float("nan"), "p_raw": float("nan")}
        t = paired_test(both.a.to_numpy(), both.b.to_numpy())
        d = (both.a - both.b).to_numpy()
        t["ci95_lo"], t["ci95_hi"] = boot_ci_mean(d)
        t["ref_mean"], t["other_mean"] = float(both.a.mean()), float(both.b.mean())
        t["seeds"] = [int(s) for s in both.index]
        return t


def family(C: Cells, ref: str, others: dict[str, str], metric: str, seeds=None) -> dict:
    out = {name: C.pair(ref, h, metric, seeds) for name, h in others.items()}
    ph = holm({k: v.get("p_raw", float("nan")) for k, v in out.items()})
    for k in out:
        out[k]["p_holm"] = ph[k]
    return out


def passes(t: dict, sign: int = +1) -> bool:
    return bool(t.get("n", 0) >= 2 and np.sign(t["mean_diff"]) == sign and t.get("p_holm", 1) < THR_P
                and sign * t.get("rank_biserial", 0) > THR_R)


# ----------------------------------------------------------------------------- khẳng định

def confirm_R1(C: Cells) -> dict:
    g = "E3"
    ref = C.h(g, "wa_r2400")
    arms = {a: C.h(g, f"{a}_r2400") for a in ("perm", "none", "q8", "tk20", "tk10", "tk5", "tk2")}
    seeds = list(range(16))
    fam = {mt: family(C, ref, arms, mt, seeds) for mt in ("acc_final", "acc_auc_norm", "acc_last24h")}
    fixed = [a for a in arms if a not in ("perm", "none")]
    best = max(fixed, key=lambda a: C.series(arms[a], "acc_final", seeds).mean())
    sigma = float(C.series(ref, "acc_final", seeds).std(ddof=1))
    acc, auc = fam["acc_final"][best], fam["acc_auc_norm"][best]
    auc_against = auc["mean_diff"] < 0 and auc.get("p_holm", 1) < THR_P
    r1a = passes(acc) and not auc_against and acc["mean_diff"] > 2 * sigma
    r1b = passes(fam["acc_final"]["perm"])
    oracle = C.series(C.h(g, "oracle_r2400"), "acc_final", seeds)
    wa = C.series(ref, "acc_final", seeds)
    return {"family": fam, "best_fixed": best, "sigma_wa_acc_final": sigma, "floor_2sigma": 2 * sigma,
            "R1a_confirmed": bool(r1a), "R1a_reasons": {"primary_passes": passes(acc),
                                                         "auc_significantly_against": bool(auc_against),
                                                         "delta_gt_2sigma": bool(acc["mean_diff"] > 2 * sigma)},
            "R1b_confirmed": bool(r1b),
            "oracle_identical_to_wa": bool(len(oracle) == len(wa) and np.allclose(oracle.sort_index(), wa.sort_index()))}


def confirm_R2(C: Cells) -> dict:
    g = "D"
    others = {"wa_vs_perm": (C.h(g, "qikan_wa"), C.h(g, "qikan_perm")),
              "waext_vs_permext": (C.h(g, "qikan_wa_ext"), C.h(g, "qikan_perm_ext"))}
    out = {k: C.pair(a, b, "acc_final", list(range(16))) for k, (a, b) in others.items()}
    ph = holm({k: v.get("p_raw", float("nan")) for k, v in out.items()})
    for k in out:
        out[k]["p_holm"] = ph[k]
    return {"tests": out, "R2_confirmed": {k: passes(v) for k, v in out.items()}}


def confirm_H5(C: Cells) -> dict:
    g = "A1"
    a, b = C.h(g, "r2400_wa_ext"), C.h(g, "r2400_wa")
    held = list(range(5, 16))
    out = {mt: C.pair(a, b, mt, held) for mt in ("acc_auc_norm", "acc_final", "acc_last24h")}
    ph = holm({k: v.get("p_raw", float("nan")) for k, v in out.items()})
    for k in out:
        out[k]["p_holm"] = ph[k]
    full = {mt: C.pair(a, b, mt, list(range(16))) for mt in out}
    return {"seeds_test": held, "tests": out, "H5_confirmed": passes(out["acc_auc_norm"]),
            "descriptive_n16": full}


def confirm_H7(C: Cells) -> dict:
    g = "B2"
    sel, test = list(range(8)), list(range(8, 16))
    res, praw = {}, {}
    crossover = None
    for u in ("0p125", "0p25", "0p5", "1"):
        lin = {a: C.h(g, f"u{u}_linear_{a}") for a in ("none", "wa_ext")}
        qk = {a: C.h(g, f"u{u}_{a}") for a in ("wa", "wa_ext", "q8", "q4")}
        bl = max(lin, key=lambda a: C.series(lin[a], "acc_final", sel).mean())
        bq = max(qk, key=lambda a: C.series(qk[a], "acc_final", sel).mean())
        t = C.pair(lin[bl], qk[bq], "acc_final", test)
        full_lin = C.series(lin[bl], "acc_final", list(range(16))).mean()
        full_q = C.series(qk[bq], "acc_final", list(range(16))).mean()
        res[u] = {"best_linear": bl, "best_qikan": bq, "test": t,
                  "mean16_linear": float(full_lin), "mean16_qikan": float(full_q)}
        praw[u] = t.get("p_raw", float("nan"))
        if crossover is None and full_q > full_lin:
            crossover = u
    ph = holm(praw)
    for u in res:
        res[u]["test"]["p_holm"] = ph[u]
        res[u]["H7_confirmed"] = passes(res[u]["test"])
    return {"seeds_select": sel, "seeds_test": test, "by_ratio": res,
            "crossover_smallest_ratio_where_qikan_wins": crossover}


# ----------------------------------------------------------------------------- độ nhạy EF (Amendment 5)

def _plan_mod():
    import importlib.util
    spec = importlib.util.spec_from_file_location("plan_journal", ROOT / "scripts" / "plan_journal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _variant(h: str, **kw) -> str:
    """cfg_hash của cùng cấu hình `h` nhưng đổi vài khoá (vd. ef='both' = thiết kế gốc)."""
    run = dict(PLAN["cfgs"][h])
    run.update(kw)
    return _PJ.cfg_hash(run)


_PJ = _plan_mod()
F_METRICS = ("acc_final", "acc_auc_norm", "acc_last24h")


def sensitivity_F(C: Cells) -> dict:
    """Phân tích định trước của Amendment 5 (THĂM DÒ / ĐỘ NHẠY; không đổi phán quyết R1/R2/H5/H7)."""
    if "F1" not in PLAN["groups"]:
        return {"skipped": "chưa có nhóm F1"}
    seeds = list(range(16))
    others = ("perm", "q8", "q4", "tk20", "tk5")
    out: dict = {"by_rate": {}, "one_station": {}, "resisc45": {}, "ef_modes": {}}
    for r in (1200, 2400, 9600):
        out["by_rate"][str(r)] = {}
        for ref in ("wa", "wa_ext"):
            h_ref = C.h("F1", f"r{r}_efclient_{ref}")
            oth = {a: C.h("F1", f"r{r}_efclient_{a}") for a in others}
            out["by_rate"][str(r)][ref] = {mt: family(C, h_ref, oth, mt, seeds) for mt in F_METRICS}
    h_ref = C.h("F1", "gssvalbard_efclient_wa")
    oth = {a: C.h("F1", f"gssvalbard_efclient_{a}") for a in ("wa_ext", "perm", "q8", "q4", "tk20")}
    out["one_station"]["wa"] = {mt: family(C, h_ref, oth, mt, seeds) for mt in F_METRICS}
    pairs = {"wa_vs_perm": ("qikan_efclient_wa", "qikan_efclient_perm"),
             "waext_vs_perm": ("qikan_efclient_wa_ext", "qikan_efclient_perm")}
    for mt in F_METRICS:
        res = {k: C.pair(C.h("F2", a), C.h("F2", b), mt, seeds) for k, (a, b) in pairs.items()}
        ph = holm({k: v.get("p_raw", float("nan")) for k, v in res.items()})
        for k in res:
            res[k]["p_holm"] = ph[k]
        out["resisc45"][mt] = res
    # (c) cùng cấu hình, ba chế độ EF: both (thiết kế gốc) / client (cài đúng) / none
    def modes(h_client: str) -> dict:
        row = {}
        for mode in ("both", "client", "none"):
            h = h_client if mode == "client" else _variant(h_client, ef=mode)
            row[mode] = {mt: (float(C.series(h, mt, seeds).mean()) if len(C.series(h, mt, seeds)) else None)
                         for mt in F_METRICS}
            row[mode]["n"] = int(len(C.series(h, "acc_final", seeds)))
            row[mode]["cfg_hash"] = h
        return row
    for r in (1200, 2400, 9600):
        for a in ("wa", "wa_ext", "perm", "q8", "q4", "tk20", "tk5"):
            out["ef_modes"][f"eurosat_r{r}_{a}"] = modes(C.h("F1", f"r{r}_efclient_{a}"))
    for a in ("wa", "wa_ext", "perm", "q8", "q4", "tk20"):
        out["ef_modes"][f"eurosat_1station_{a}"] = modes(C.h("F1", f"gssvalbard_efclient_{a}"))
        out["ef_modes"][f"resisc45_qikan_{a}"] = modes(C.h("F2", f"qikan_efclient_{a}"))
    for a in ("wa_ext", "q4", "tk20"):
        out["ef_modes"][f"resisc45_linear_{a}"] = modes(C.h("F2", f"linear_efclient_{a}"))
    return out


def confirm_A6(C: Cells) -> dict:
    """Amendment 6: family hiệu chỉnh (ef=client), Holm m = 5, quy tắc GIỮ / HẠ MỨC / RÚT."""
    if "F1" not in PLAN["groups"]:
        return {"skipped": "chưa có nhóm F1"}
    all16, s5, s8 = list(range(16)), list(range(5, 16)), list(range(8, 16))
    spec = {
        "R1b-c": (C.h("F1", "r2400_efclient_wa"), C.h("F1", "r2400_efclient_perm"), "acc_final", all16),
        "R2-c": (C.h("F2", "qikan_efclient_wa"), C.h("F2", "qikan_efclient_perm"), "acc_final", all16),
        "R2x-c": (C.h("F2", "qikan_efclient_wa_ext"), C.h("F2", "qikan_efclient_perm"), "acc_final", all16),
        "H5-c": (C.h("F1", "r2400_efclient_wa_ext"), C.h("F1", "r2400_efclient_wa"), "acc_auc_norm", s5),
    }
    qk = {a: C.h("F1", f"r2400_efclient_{a}") for a in ("wa", "wa_ext", "q8", "q4")}
    have = {a: h for a, h in qk.items() if len(C.series(h, "acc_final", list(range(8)))) == 8}
    # chỉ chọn khi ĐỦ cả bốn ứng viên (chọn trên tập thiếu = chọn sai luật định trước)
    best_q = max(have, key=lambda a: C.series(have[a], "acc_final", list(range(8))).mean()) \
        if len(have) == len(qk) else None
    if best_q:
        spec["H7-c"] = (C.h("B2", "u0p25_linear_none"), qk[best_q], "acc_final", s8)
    res, praw = {}, {}
    for k, (ha, hb, mt, seeds) in spec.items():
        t = C.pair(ha, hb, mt, seeds)
        side = {m: C.pair(ha, hb, m, seeds) for m in F_METRICS if m != mt}
        res[k] = {"metric": mt, "seeds": seeds, "test": t, "other_metrics": side,
                  "sign_disagreement": bool(any(np.sign(v.get("mean_diff", np.nan)) != np.sign(t.get("mean_diff", np.nan))
                                                for v in side.values() if np.isfinite(v.get("mean_diff", np.nan))))}
        praw[k] = t.get("p_raw", float("nan"))
    ph = holm(praw)
    for k in res:
        t = res[k]["test"]
        t["p_holm"] = ph[k]
        md = t.get("mean_diff", float("nan"))
        if not np.isfinite(md):
            res[k]["verdict"] = "PENDING"
        elif passes(t):
            res[k]["verdict"] = "KEEP"
        elif md > 0:
            res[k]["verdict"] = "QUALIFY"
        else:
            res[k]["verdict"] = "WITHDRAW"
    return {"family": res, "h7_best_qikan_client": best_q,
            "rule": "KEEP: đạt ngưỡng Amendment 4 trong family Holm m=5; QUALIFY: cùng chiều, không đạt; "
                    "WITHDRAW: mean Δ ngược chiều"}


def describe_A6(C: Cells, m: pd.DataFrame) -> dict:
    """Báo kèm (mô tả) của Amendment 6: (i) baseline ở chế độ EF tốt nhất; (ii) phơi nhiễm của permuted."""
    if "F1" not in PLAN["groups"]:
        return {}
    out: dict = {"best_ef_baselines": {}, "uplink_mix": {}}
    sel, test = list(range(8)), list(range(8, 16))
    for r in (1200, 2400, 9600):
        h_wa = C.h("F1", f"r{r}_efclient_wa")
        for a in ("q8", "q4", "tk20", "tk5", "wa_ext", "perm"):
            h_c = C.h("F1", f"r{r}_efclient_{a}")
            cand = {"client": h_c, "none": _variant(h_c, ef="none")}
            cand = {k: h for k, h in cand.items() if len(C.series(h, "acc_final", sel))}
            if not cand:
                continue
            best = max(cand, key=lambda k: C.series(cand[k], "acc_final", sel).mean())
            out["best_ef_baselines"][f"r{r}_{a}"] = {"best_mode": best,
                                                    "test": C.pair(h_wa, cand[best], "acc_final", test)}
    for tag in ("r2400_efclient_wa", "r2400_efclient_perm", "r2400_efclient_wa_ext"):
        h = C.h("F1", tag)
        r = m[(m.cfg_hash == h) & m.seed.isin(range(16))]   # A6 = seed 0–15; G1 dùng chung cfg với seed 16–31
        if r.empty:
            continue
        tot: dict = {}
        for js in r["level_hist_up"].dropna():
            for k, v in json.loads(js).items():
                tot[k] = tot.get(k, 0) + v
        s = sum(tot.values()) or 1
        out["uplink_mix"][tag] = {"share": {k: v / s for k, v in sorted(tot.items(), key=lambda kv: -kv[1])},
                                  "topk_share": sum(v for k, v in tot.items() if k.startswith("topk")) / s,
                                  "up_ok_frac": float(r.up_ok.sum() / max(r.up_try.sum(), 1)),
                                  "down_ok_frac": float(r.down_ok.sum() / max(r.down_try.sum(), 1))}
    return out


A7_REGIMES = {"gssvalbard": "1 station", "gssvalbard+punta_arenas": "2 stations", "r1200": "1.2 kbps",
              "u0p125": "uplink 1/8"}


def _fam_holm(C: Cells, spec: dict, seeds: list[int]) -> dict:
    """Một family Holm định trước: spec = {mã: (h_ref, h_other, metric)}; kèm 2 chỉ số còn lại + cờ khác dấu."""
    res, praw = {}, {}
    for k, (ha, hb, mt) in spec.items():
        t = C.pair(ha, hb, mt, seeds)
        side = {m: C.pair(ha, hb, m, seeds) for m in F_METRICS if m != mt}
        md = t.get("mean_diff", float("nan"))
        res[k] = {"metric": mt, "test": t, "other_metrics": side,
                  "sign_disagreement": bool(np.isfinite(md) and any(
                      np.isfinite(v.get("mean_diff", np.nan)) and np.sign(v["mean_diff"]) != np.sign(md)
                      for v in side.values()))}
        praw[k] = t.get("p_raw", float("nan"))
    ph = holm(praw)
    for k in res:
        t = res[k]["test"]
        t["p_holm"] = ph[k]
        n_ok = t.get("n", 0) == len(seeds)
        res[k]["verdict"] = ("PENDING" if not n_ok else "CONFIRMED" if passes(t) else "NOT_CONFIRMED")
    return res


def confirm_A7(C: Cells) -> dict:
    """Amendment 7: khẳng định trên seed 16–31, ef=client. A7-1 (m = 3), A7-2 (m = 8), cộng phần mô tả."""
    if "G1" not in PLAN["groups"]:
        return {"skipped": "chưa có nhóm G1"}
    seeds = list(range(16, 32))
    g1 = lambda t: C.h("G1", t)  # noqa: E731
    a71 = _fam_holm(C, {"R1b-r": (g1("efclient_wa"), g1("efclient_perm"), "acc_final"),
                        "R2-r": (C.h("G2", "qikan_efclient_wa"), C.h("G2", "qikan_efclient_perm"), "acc_final"),
                        "H5-r": (g1("efclient_wa_ext"), g1("efclient_wa"), "acc_auc_norm")}, seeds)
    spec2 = {f"{rho}:{lad}": (g1(f"{rho}_efclient_{lad}"), g1(f"{rho}_efclient_q4"), "acc_final")
             for rho in A7_REGIMES for lad in ("wa", "wa_ext")}
    a72 = _fam_holm(C, spec2, seeds)
    regime = {}
    for rho in A7_REGIMES:
        v = [a72[f"{rho}:{lad}"]["verdict"] for lad in ("wa", "wa_ext")]
        regime[rho] = ("PENDING" if "PENDING" in v else "WINDOW_INFO_PAYS" if "CONFIRMED" in v else "NOT_SHOWN")
    desc: dict = {}
    for rho in [""] + list(A7_REGIMES):
        pre = f"{rho}_" if rho else ""
        for lad in ("wa", "wa_ext"):
            h = g1(f"{pre}efclient_{lad}")
            for oth, tag in (("q8", f"{pre}efclient_q8"), ("tk20_noEF", f"{pre}efnone_tk20")) + \
                    ((("q4", f"{pre}efclient_q4"),) if not rho else ()):
                desc[f"{rho or 'base'}:{lad}-{oth}"] = {m: C.pair(h, g1(tag), m, seeds) for m in F_METRICS}
    desc["R2x:wa_ext-perm"] = {m: C.pair(C.h("G2", "qikan_efclient_wa_ext"), C.h("G2", "qikan_efclient_perm"),
                                         m, seeds) for m in F_METRICS}
    return {"seeds": seeds, "A7_1": a71, "A7_2": a72, "regime_verdict": regime, "describe": desc,
            "rule": "ngưỡng Amendment 4 trong family Holm; ρ 'WINDOW_INFO_PAYS' khi ≥1 thang đạt ngưỡng (m = 8)"}


# ----------------------------------------------------------------------------- thăm dò

def _p(c, k, default=None):
    return c["params"].get(k, default)


EXPLORE = {
    # group: (hàm tầng, hàm "là tham chiếu")
    "E2": (lambda c: _p(c, "algo"), lambda c: _p(c, "arm") == "wa"),
    "E3": (lambda c: _p(c, "rate_down_bps", 2400), lambda c: _p(c, "arm") == "wa"),
    "E4": (lambda c: f"{_p(c, 'partition', 'dirichlet')}:{_p(c, 'alpha', '')}", lambda c: _p(c, "arm") == "wa"),
    "E5c": (lambda c: f"{_p(c, 'family')}:{_p(c, 'budget', '')}", lambda c: _p(c, "arm") == "none"),
    "A1": (lambda c: _p(c, "rate_down_bps"), lambda c: _p(c, "arm") == "wa"),
    "A2": (lambda c: "all", lambda c: c["tag"] == "wa"),
    "A3": (lambda c: _p(c, "arm"), lambda c: _p(c, "ef") == "both"),
    "B1": (lambda c: _p(c, "rate_down_bps"), lambda c: _p(c, "arm") == "q8"),
    "B2": (lambda c: _p(c, "rate_up_ratio"), lambda c: _p(c, "arm") == "q8" and not _p(c, "family")),
    "B3": (lambda c: _p(c, "rate_down_bps"), lambda c: _p(c, "family") == "linear" and _p(c, "arm") == "none"),
    "C1": (lambda c: json.dumps(_p(c, "gs_subset") or _p(c, "passes")), lambda c: _p(c, "arm") == "q8"),
    "C2": (lambda c: _p(c, "arm"), lambda c: _p(c, "buffer_k") == 4),
    "C3": (lambda c: f"{_p(c, 'arm')}:m{_p(c, 'margin', 0)}", lambda c: _p(c, "duration_noise_s") == 0),
    "C4": (lambda c: "all", lambda c: _p(c, "arm") == "q8"),
    "D": (lambda c: f"{_p(c, 'rate_down_bps', 2400)}", lambda c: _p(c, "family") == "qikan" and _p(c, "arm") == "q8"),
    "F1": (lambda c: f"{_p(c, 'rate_down_bps', 2400)}:{json.dumps(_p(c, 'gs_subset'))}:{_p(c, 'ef')}",
           lambda c: _p(c, "arm") == "wa"),
    "F2": (lambda c: f"{_p(c, 'family')}:{_p(c, 'ef')}", lambda c: _p(c, "arm") == "wa"),
}


def explore(C: Cells) -> pd.DataFrame:
    rows = []
    for g, (stratum, is_ref) in EXPLORE.items():
        if g not in PLAN["groups"]:
            continue
        cells = PLAN["groups"][g]["cells"]
        strata: dict = {}
        for c in cells:
            strata.setdefault(str(stratum(c)), []).append(c)
        for s, cs in strata.items():
            refs = [c for c in cs if is_ref(c)]
            if not refs:
                continue
            ref = refs[0]
            for mt in ("acc_final", "acc_auc_norm", "acc_last24h"):
                # seed của CELL tham chiếu: cfg dùng chung giữa các wave (vd. F1 seed 0–15, G1 seed 16–31)
                fam = family(C, ref["cfg_hash"], {c["tag"]: c["cfg_hash"] for c in cs if c is not ref}, mt,
                             ref["seeds"])
                for tag, t in fam.items():
                    rows.append({"group": g, "stratum": s, "ref": ref["tag"], "other": tag, "metric": mt,
                                 "n": t.get("n"), "ref_mean": t.get("ref_mean"), "other_mean": t.get("other_mean"),
                                 "delta_ref_minus_other": t.get("mean_diff"), "ci95_lo": t.get("ci95_lo"),
                                 "ci95_hi": t.get("ci95_hi"), "p_raw": t.get("p_raw"), "p_holm": t.get("p_holm"),
                                 "rank_biserial": t.get("rank_biserial"),
                                 # chỉ E3 @2,4 kbps trùng family R1 (khẳng định); mọi tầng khác là thăm dò.
                                 # p của R1 đọc từ confirmatory.json, không từ file này.
                                 "exploratory": not (g == "E3" and str(s) in ("2400", "2400.0"))})
    return pd.DataFrame(rows)


def determinism(m: pd.DataFrame) -> dict:
    p = RUNS / "determinism.csv"
    det = pd.read_csv(p) if p.exists() and p.stat().st_size > 2 else pd.DataFrame()
    can = det[det.rid.isin(PLAN["canary"])] if len(det) else det
    return {"n_duplicated_jobs": int(len(det)), "n_mismatch": int((~det.identical).sum()) if len(det) else 0,
            "canary_rows": int(len(can)), "canary_all_identical": bool(len(can) and can.identical.all()),
            "cpu_models": sorted(m.fp_cpu.dropna().unique().tolist()) if "fp_cpu" in m else [],
            "runs_per_cpu": m.fp_cpu.value_counts().to_dict() if "fp_cpu" in m else {}}


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    m = load()
    C = Cells(m)
    cells = cell_table(m)
    cells.to_csv(OUT / "cells.csv", index=False)
    print(f"[cell] {len(cells)} cell, đủ seed: {(cells.n == cells.n_expected).sum()}")
    conf = {}
    for name, fn in (("R1", confirm_R1), ("R2", confirm_R2), ("H5", confirm_H5), ("H7", confirm_H7),
                     ("A6", confirm_A6), ("A7", confirm_A7)):
        try:
            conf[name] = fn(C)
        except KeyError as e:
            conf[name] = {"skipped": f"thiếu cell {e}"}
    (OUT / "confirmatory.json").write_text(json.dumps(jsonable(conf), indent=1, ensure_ascii=False), encoding="utf-8")
    try:
        sens = sensitivity_F(C)
    except KeyError as e:
        sens = {"skipped": f"thiếu cell {e}"}
    if "skipped" not in sens:
        sens["A6_describe"] = describe_A6(C, m)
    (OUT / "sensitivity_F.json").write_text(json.dumps(jsonable(sens), indent=1, ensure_ascii=False),
                                            encoding="utf-8")
    print(f"[sens] F: {'skipped: ' + sens['skipped'] if 'skipped' in sens else 'ok'}")
    ex = explore(C)
    ex.to_csv(OUT / "paired_explore.csv", index=False)
    det = determinism(m)
    (OUT / "determinism.json").write_text(json.dumps(jsonable(det), indent=1, ensure_ascii=False), encoding="utf-8")
    write_manifest(OUT, "journal_stats", {"plan_groups": sorted(PLAN["groups"])},
                   extra={"n_runs": int(len(m)), "outputs": ["cells.csv", "confirmatory.json",
                                                             "paired_explore.csv", "determinism.json",
                                                             "sensitivity_F.json"]})
    for k, v in conf.items():
        if k == "A6" and "family" in v:
            print(f"[conf] A6: " + ", ".join(f"{c}={d['verdict']}" for c, d in v["family"].items()))
            continue
        if k == "A7" and "A7_1" in v:
            print("[conf] A7-1: " + ", ".join(f"{c}={d['verdict']}" for c, d in v["A7_1"].items()))
            print("[conf] A7-2: " + ", ".join(f"{c}={d}" for c, d in v["regime_verdict"].items()))
            continue
        brief = {kk: vv for kk, vv in v.items() if kk.endswith("confirmed") or kk in ("best_fixed", "skipped",
                                                                                      "crossover_smallest_ratio_where_qikan_wins")}
        print(f"[conf] {k}: {brief}")
    print(f"[det ] {det}")


if __name__ == "__main__":
    main()
