"""Hình cho bản journal (khổ IEEE hai cột) — từ results/j/stats + results/j/runs.

    python scripts/build_figures_journal.py            # -> journal/figures/*.pdf|png
    P5_J=<thư mục> P5_FIG=<thư mục> python scripts/build_figures_journal.py   # fixture dev

Quy ước (skill dataviz): màu gắn CỐ ĐỊNH theo chính sách nén ở mọi hình (palette
categorical đã chạy validate_palette.js: PASS, contrast WARN ⇒ mọi series có
marker/kiểu nét + nhãn trực tiếp hoặc legend); baseline "không nén" màu xám trung
tính; dải = 95 % CI của trung bình qua seed (t-Student). Lưới và trục mảnh, nhạt.
Ô thiếu dữ liệu: panel ghi "pending", không bịa số. SOURCE_DATE_EPOCH ghim để
PDF tái lập byte.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sst  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
import sys  # noqa: E402

sys.path.insert(0, str(ROOT))
J = Path(os.environ.get("P5_J", ROOT / "results" / "j"))
FIG = Path(os.environ.get("P5_FIG", ROOT / "journal" / "figures"))
PLAN = json.loads((ROOT / "configs" / "journal" / "_plan.json").read_text(encoding="utf-8"))

COL_W, FULL_W = 3.5, 7.16          # IEEE: một cột / toàn trang (inch)
INK, INK2, GRID, SURF = "#191919", "#666666", "#e8e8e8", "#ffffff"
NEUTRAL = "#8f8e89"
# palette categorical (dataviz reference, light) — gán theo THỰC THỂ, không theo thứ hạng
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
ARM = {  # nhãn, màu, kiểu nét, marker
    "wa": ("Window-aware (prereg. ladder)", BLUE, "-", "o"),
    "wa_ext": ("Window-aware (Pareto ladder)", AQUA, "-", "D"),
    "wa_dense": ("Window-aware (dense-only ladder)", VIOLET, "-", "P"),
    "wa_skip8": ("Window-aware (send q8 or skip)", RED, "-", "X"),
    "wa_skip4": ("Window-aware (send q4 or skip)", GREEN, "-", "*"),
    "oracle": ("Oracle", BLUE, ":", "o"),
    "perm": ("Permuted-schedule control", YELLOW, "--", "v"),
    "perm_ext": ("Permuted control (Pareto)", YELLOW, "--", "v"),
    "perm_dense": ("Permuted control (dense)", YELLOW, ":", "v"),
    "q8": ("Fixed 8-bit", ORANGE, "-", "s"),
    "q4": ("Fixed 4-bit", MAGENTA, "-", "^"),
    "q2": ("Fixed 2-bit", VIOLET, "-.", "<"),
    "tk20": ("Fixed top-20% 8-bit", GREEN, "-.", ">"),
    "tk10": ("Fixed top-10% 4-bit", GREEN, ":", ">"),
    "tk5": ("Fixed top-5% 4-bit", RED, "-.", "h"),
    "tk2": ("Fixed top-2% 4-bit", RED, ":", "h"),
    "none": ("No compression", NEUTRAL, "-", "x"),
}
LV_LABEL = {"none": "fp32", "q8": "8-bit", "q4": "4-bit", "q2": "2-bit", "topk20_q8": "top-20% 8-bit",
            "topk10_q4": "top-10% 4-bit", "topk5_q4": "top-5% 4-bit", "topk2_q4": "top-2% 4-bit"}
FAMILY = {"linear": ("Linear", GREEN, "s"), "mlp": ("MLP", VIOLET, "^"), "kan": ("B-spline KAN", RED, "v"),
          "qikan": ("QI-KAN (Fourier)", BLUE, "o")}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK2, "axes.linewidth": 0.6,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
    "legend.frameon": False, "lines.linewidth": 1.3, "lines.markersize": 4, "savefig.dpi": 300,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "pdf.fonttype": 42, "figure.dpi": 150,
})


# ----------------------------------------------------------------------------- dữ liệu

def _load():
    cells = pd.read_csv(J / "stats" / "cells.csv")
    cv = pd.read_csv(J / "runs" / "curves.csv.gz") if (J / "runs" / "curves.csv.gz").exists() else None
    conf = json.loads((J / "stats" / "confirmatory.json").read_text(encoding="utf-8"))
    m = pd.read_csv(J / "runs" / "metrics.csv")
    return cells, cv, conf, m


CELLS, CURVES, CONF, MET = _load()


def cell(group: str, tag: str) -> pd.Series | None:
    r = CELLS[(CELLS.group == group) & (CELLS.tag == tag)]
    if not len(r) or r.iloc[0].n == 0:
        return None
    return r.iloc[0]


def hsh(group: str, tag: str) -> str:
    for c in PLAN["groups"][group]["cells"]:
        if c["tag"] == tag:
            return c["cfg_hash"]
    raise KeyError(tag)


def curve_band(group: str, tag: str, col: str = "acc", smooth_h: int = 0):
    """Trung bình ± 95 % CI (t) qua seed theo thời gian (giờ); `smooth_h` > 0: trung bình
    trượt căn giữa (giờ) áp lên từng seed trước khi lấy trung bình — CHỈ để hiển thị."""
    if CURVES is None:
        return None
    h = hsh(group, tag)
    seeds = next(c["seeds"] for c in PLAN["groups"][group]["cells"] if c["tag"] == tag)
    rids = [f"{h}_s{s}" for s in seeds]
    d = CURVES[CURVES.rid.isin(rids)]
    if d.empty:
        return None
    p = d.pivot_table(index="t_h", columns="rid", values=col)
    if smooth_h:
        p = p.rolling(smooth_h, center=True, min_periods=1).mean()
    n = p.notna().sum(1)
    mu = p.mean(1)
    se = p.std(1, ddof=1) / np.sqrt(n)
    tq = sst.t.ppf(0.975, np.maximum(n - 1, 1))
    return p.index.to_numpy() / 24.0, 100 * mu.to_numpy(), 100 * (mu - tq * se).to_numpy(), \
        100 * (mu + tq * se).to_numpy(), int(n.max())


def pct(v):
    return 100 * v


def save(fig, name: str):
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{name}.{ext}", metadata={"CreationDate": None} if ext == "pdf" else None)
    plt.close(fig)
    print(f"[fig ] {name}")


def pending(ax, msg="pending"):
    ax.text(0.5, 0.5, msg, transform=ax.transAxes, ha="center", va="center", color=INK2, fontsize=7)


def errdot(ax, x, r: pd.Series | None, metric: str, arm: str, label=None, dx=0.0, scale=100.0, **kw):
    if r is None or f"{metric}_mean" not in r or pd.isna(r[f"{metric}_mean"]):
        return False
    _, col, ls, mk = ARM.get(arm, (arm, INK2, "-", "o"))
    y, lo, hi = scale * r[f"{metric}_mean"], scale * r[f"{metric}_lo"], scale * r[f"{metric}_hi"]
    ax.errorbar(x + dx, y, yerr=[[y - lo], [hi - y]], fmt=mk, color=col, ms=4, mfc=col, mec=SURF, mew=0.5,
                elinewidth=0.9, capsize=1.5, label=label, zorder=3, **kw)
    return True


# ----------------------------------------------------------------------------- F2 hình học

def fig_geometry():
    fig, (a, b) = plt.subplots(1, 2, figsize=(FULL_W, 2.0), gridspec_kw={"wspace": 0.28})
    e0 = ROOT / "results" / "e0_orbit"
    for name, col, lab in (("planet", BLUE, "Planet (20 Flock, real TLE)"), ("walker", ORANGE, "Walker 4×5 @ 550 km")):
        p = e0 / f"passes_{name}.csv"
        if p.exists():
            d = pd.read_csv(p)
            a.hist(d.duration_s, bins=np.arange(0, 660, 15), histtype="step", color=col, lw=1.2, label=lab,
                   density=True)
    a.set_xlabel("pass duration (s)")
    a.set_ylabel("density")
    a.legend(loc="upper left")
    a.set_title("(a) Pass durations, 4 ground stations, 10° mask", loc="left")
    d = pd.read_csv(e0 / "passes_planet.csv")
    dur = np.sort(d.duration_s.to_numpy())
    ecdf = np.arange(1, len(dur) + 1) / len(dur)
    for rate, col, ls in ((1200, YELLOW, "--"), (2400, BLUE, "-"), (9600, AQUA, "-.")):
        cap_up = rate * 0.25 * np.maximum(dur - 10, 0) / 8 / 1024
        b.plot(cap_up, ecdf, color=col, ls=ls, lw=1.2, label=f"{rate/1000:g} kbps")
    payload = {"QI-KAN 19.5k, fp32": 81460, "QI-KAN 8-bit ≈ linear fp32": 20374, "QI-KAN 4-bit": 10193}
    for k, v in payload.items():
        b.axvline(v / 1024, color=INK2, lw=0.6, zorder=1)
        b.text(v / 1024 * 0.97, 1.0, k, rotation=90, va="top", ha="right", fontsize=5.5, color=INK2)
    b.set_xscale("log")
    b.set_xlim(2, 200)
    b.set_xticks([2, 5, 10, 20, 50, 100, 200], ["2", "5", "10", "20", "50", "100", "200"])
    b.minorticks_off()
    b.set_xlabel("uplink window capacity (KiB, log); uplink = downlink / 4")
    b.set_ylabel("fraction of passes ≤ x")
    b.set_title("(b) Window capacity vs. update size", loc="left")
    b.legend(loc="center left", bbox_to_anchor=(0.0, 0.45), fontsize=5.5, title="downlink rate",
             title_fontsize=5.5, alignment="left")
    save(fig, "fig02_geometry")


# ----------------------------------------------------------------------------- F3 acc theo thời gian

def best_fixed(rate: int):
    """Mức cố định có mean acc@7d cao nhất trong MỌI mức đã chạy ở rate đó (q8, q4, q2 từ B1; top-k từ E3)."""
    best, bv = None, -1
    cands = [("E3", f"{a}_r{rate}", a) for a in ("q8", "tk20", "tk10", "tk5", "tk2")]
    cands += [("B1", f"r{rate}_{a}", a) for a in ("q4", "q2")]
    for g, t, a in cands:
        r = cell(g, t)
        if r is not None and r.acc_final_mean > bv:
            best, bv = (g, t, a), r.acc_final_mean
    return best


def fig_time():
    rates = (1200, 2400, 9600, 38400)
    fig, axs = plt.subplots(1, 4, figsize=(FULL_W, 2.1), sharey=True, gridspec_kw={"wspace": 0.08})
    handles = {}
    for ax, rate in zip(axs, rates):
        bf = best_fixed(rate)
        for arm, role in (("none", "none"), ("perm", "perm"), ("best", "best"), ("wa", "wa")):
            if role == "best":
                if bf is None:
                    continue
                band = curve_band(bf[0], bf[1], smooth_h=6)
            else:
                band = curve_band("E3", f"{arm}_r{rate}", smooth_h=6)
            if band is None:
                continue
            t, mu, lo, hi, n = band
            # vai trò "mức cố định tốt nhất" có MỘT màu cố định (cam) dù mức cụ thể đổi theo rate
            lab, col, ls = (("Best fixed level at that rate", ORANGE, "-") if role == "best" else ARM[arm][:3])
            ax.fill_between(t, lo, hi, color=col, alpha=0.18, lw=0)
            (h,) = ax.plot(t, mu, color=col, ls=ls, lw=1.1)
            handles.setdefault(lab, h)
        short_lv = {"q8": "8-bit", "q4": "4-bit", "q2": "2-bit", "tk20": "top-20% 8b", "tk10": "top-10% 4b",
                    "tk5": "top-5% 4b", "tk2": "top-2% 4b"}
        ax.set_title(f"{rate/1000:g} kbps" + (f" · best fixed: {short_lv[bf[2]]}" if bf else ""), fontsize=7)
        ax.set_xlim(0, 7)
        ax.set_ylim(0, 100)
        ax.set_xlabel("time (days)")
    axs[0].set_ylabel("test accuracy (%)")
    fig.legend(handles.values(), handles.keys(), loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.08))
    save(fig, "fig03_time_by_rate")


# ----------------------------------------------------------------------------- F4 forest R1

def fig_forest():
    r1 = CONF.get("R1", {})
    if "family" not in r1:
        return
    arms = ["perm", "q8", "tk20", "tk10", "tk5", "tk2", "none"]
    mets = [("acc_final", "acc@7d"), ("acc_auc_norm", "normalised AUC"), ("acc_last24h", "mean of last 24 h")]
    fig, axs = plt.subplots(1, 3, figsize=(FULL_W, 2.0), sharey=True, gridspec_kw={"wspace": 0.08})
    y = np.arange(len(arms))[::-1]
    for ax, (mk, lab) in zip(axs, mets):
        fam = r1["family"][mk]
        XL = 25.0
        for yi, a in zip(y, arms):
            t = fam.get(a, {})
            if t.get("mean_diff") is None:
                continue
            d, lo, hi = 100 * t["mean_diff"], 100 * t["ci95_lo"], 100 * t["ci95_hi"]
            sig = (t.get("p_holm") or 1) < 0.05
            col = ARM[a][1]
            if abs(d) > XL:   # ngoài khung: mũi tên ở mép + số
                xe = np.sign(d) * XL
                ax.plot(xe, yi, ">" if d > 0 else "<", color=col, ms=5, mec=col, mfc=col if sig else SURF)
                ax.text(xe - np.sign(d) * 1.2, yi + 0.28, f"{d:+.1f}", ha="right" if d > 0 else "left",
                        fontsize=6, color=INK2)
                continue
            ax.plot([max(lo, -XL), min(hi, XL)], [yi, yi], color=col, lw=1.2, solid_capstyle="round")
            ax.plot(d, yi, ARM[a][3], color=col, mfc=col if sig else SURF, mec=col, ms=4.5, mew=1.0, zorder=3)
        ax.axvline(0, color=INK2, lw=0.7)
        ax.set_xlim(-XL * 1.08, XL * 1.08)
        ax.set_title(lab, fontsize=7)
        ax.set_xlabel("Δ = window-aware − arm (points)")
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(y, [ARM[a][0] for a in arms])
    fig.text(0.99, -0.14, "Paired over seeds 0–15 (n = 16); bars: bootstrap 95% CI; filled marker: $p_{\\mathrm{Holm}}$ < 0.05; "
                          "arrows (arm colour): |Δ| > 25 points (value printed). Top-k arms: server-side EF defect, Amendment 5.",
             ha="right", fontsize=6, color=INK2)
    save(fig, "fig04_forest_R1")


# ----------------------------------------------------------------------------- F5 cơ chế

def fig_mechanism():
    fig = plt.figure(figsize=(FULL_W, 2.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1.0, 1.15], wspace=0.42)
    a, b, c = (fig.add_subplot(gs[i]) for i in range(3))
    # (a) thang nén: acc@7d và AUC, 2 rate
    arms = ["wa", "wa_ext", "wa_dense", "wa_skip4", "wa_skip8", "q8", "q4", "q2", "perm", "perm_ext"]
    y = np.arange(len(arms))[::-1]
    ok = False
    for rate, dy, mfc in ((2400, 0.17, None), (1200, -0.17, SURF)):
        for yi, arm in zip(y, arms):
            r = cell("A1", f"r{rate}_{arm}")
            if r is None:
                continue
            ok = True
            col, mk = ARM[arm][1], ARM[arm][3]
            yv, lo, hi = pct(r.acc_final_mean), pct(r.acc_final_lo), pct(r.acc_final_hi)
            a.plot([lo, hi], [yi + dy] * 2, color=col, lw=1.0)
            a.plot(yv, yi + dy, mk, color=col, mfc=mfc or col, mec=col, ms=4, mew=0.9)
    if ok:
        a.set_yticks(y, [ARM[x][0].replace("Window-aware ", "WA ").replace("Permuted control", "Permuted")
                         for x in arms], fontsize=6)
        a.set_xlabel("acc@7d (%)")
        a.plot([], [], "o", color=INK2, label="2.4 kbps")
        a.plot([], [], "o", color=INK2, mfc=SURF, label="1.2 kbps")
        a.legend(loc="lower left", fontsize=6)
        a.grid(axis="y", visible=False)
    else:
        pending(a)
    a.set_title("(a) Ladder composition (A1)", loc="left")
    # (b) mức nén được dùng theo chiều, 2,4 kbps
    lv_order = ["none", "q8", "q4", "q2", "topk20_q8", "topk10_q4", "topk5_q4", "topk2_q4"]
    lv_col = {"none": NEUTRAL, "q8": ORANGE, "q4": MAGENTA, "q2": VIOLET, "topk20_q8": GREEN, "topk10_q4": "#4dae5c",
              "topk5_q4": RED, "topk2_q4": "#f08a8b"}
    bars = []
    for arm in ("wa", "wa_ext", "wa_dense"):
        for direc in ("down", "up"):
            h_a1 = _try_hash("A1", f"r2400_{arm}")
            r = MET[(MET.cfg_hash == h_a1) & (MET.seed < 16)] if h_a1 else None
            col = f"level_hist_{direc}"
            if r is None or r.empty or col not in r:
                continue
            tot: dict = {}
            for js in r[col].dropna():
                for k, v in json.loads(js).items():
                    tot[k] = tot.get(k, 0) + v
            s = sum(tot.values()) or 1
            short = {"wa": "prereg.", "wa_ext": "Pareto", "wa_dense": "dense"}[arm]
            bars.append((short, direc, {k: v / s for k, v in tot.items()}))
    if bars:
        xs = np.array([i + 0.45 * (i // 2) for i in range(len(bars))])
        bottom = np.zeros(len(bars))
        for lv in lv_order:
            vals = np.array([bb[2].get(lv, 0.0) for bb in bars])
            if vals.sum() == 0:
                continue
            b.bar(xs, vals, bottom=bottom, color=lv_col[lv], width=0.72, edgecolor=SURF, lw=0.6, label=LV_LABEL[lv],
                  hatch={"topk20_q8": "////", "topk10_q4": "\\\\\\\\", "topk5_q4": "xxxx", "topk2_q4": "...."}.get(lv))
            bottom += vals
        b.set_xticks(xs, [bb[1] for bb in bars], fontsize=6)
        for i in range(0, len(bars), 2):
            b.text(xs[i:i + 2].mean(), -0.15, bars[i][0], transform=b.get_xaxis_transform(), ha="center",
                   va="top", fontsize=6.5, color=INK)
        b.set_ylabel("share of transmissions")
        b.set_ylim(0, 1)
        b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=4, fontsize=5.5, handlelength=1.0,
                 columnspacing=0.8)
        b.grid(axis="x", visible=False)
    else:
        pending(b)
    b.set_title("(b) Levels chosen, 2.4 kbps", loc="left")
    # (c) error feedback: đường cong top-k và wa, bật/tắt EF
    drew = False
    for arm in ("tk20", "wa"):
        for ef, ls in (("both", "-"), ("none", ":")):
            band = curve_band("A3", f"ef{ef}_{arm}")
            if band is None:
                continue
            t, mu, lo, hi, n = band
            col = ARM[arm][1]
            c.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
            c.plot(t, mu, color=col, ls=ls, lw=1.1, label=f"{ARM[arm][0].split(' (')[0]}, EF {'on' if ef == 'both' else 'off'}")
            drew = True
    if drew:
        c.set_xlim(0, 7)
        c.set_ylim(0, 100)
        c.set_xlabel("time (days)")
        c.set_ylabel("test accuracy (%)")
        c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=2, fontsize=5.5, handlelength=1.8,
                 columnspacing=0.8)
    else:
        pending(c)
    c.set_title("(c) Error feedback (A3)", loc="left")
    save(fig, "fig05_mechanism")


def _try_hash(g, t):
    try:
        return hsh(g, t)
    except KeyError:
        return None


# ----------------------------------------------------------------------------- F6 bản đồ chế độ

def fig_regime():
    fig, (a, b) = plt.subplots(1, 2, figsize=(FULL_W, 2.5), gridspec_kw={"wspace": 0.25})
    rates = [1200, 1800, 2400, 3600, 4800, 9600]
    for arm in ("none", "perm_ext", "q2", "q4", "q8", "wa", "wa_ext"):
        xs, ys, lo, hi = [], [], [], []
        for r in rates:
            c = cell("B1", f"r{r}_{arm}")
            if c is None:
                continue
            xs.append(r / 1000)
            ys.append(pct(c.acc_final_mean))
            lo.append(pct(c.acc_final_lo))
            hi.append(pct(c.acc_final_hi))
        if not xs:
            continue
        lab, col, ls, mk = ARM[arm]
        a.fill_between(xs, lo, hi, color=col, alpha=0.15, lw=0)
        a.plot(xs, ys, color=col, ls=ls, marker=mk, ms=3.5, mec=SURF, mew=0.4, label=lab)
    a.set_xscale("log")
    a.set_xticks([1.2, 1.8, 2.4, 3.6, 4.8, 9.6], ["1.2", "1.8", "2.4", "3.6", "4.8", "9.6"])
    a.minorticks_off()
    a.set_xlabel("downlink rate (kbps, log); uplink = rate / 4")
    a.set_ylabel("acc@7d (%)")
    a.set_ylim(0, 100)
    a.set_title("(a) Policy × link rate (B1), QI-KAN 19.5k", loc="left")
    if not a.lines:
        pending(a)
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=5.5, ncol=3, columnspacing=0.8)
    ratios = [0.125, 0.25, 0.5, 1.0]
    rl = {0.125: "0p125", 0.25: "0p25", 0.5: "0p5", 1.0: "1"}
    series = [("wa", None, "QI-KAN, " + ARM["wa"][0]), ("wa_ext", None, "QI-KAN, " + ARM["wa_ext"][0]),
              ("q8", None, "QI-KAN, " + ARM["q8"][0]), ("q4", None, "QI-KAN, " + ARM["q4"][0]),
              ("none", "linear", "Linear head, no compression"),
              ("wa_ext", "linear", "Linear head, window-aware (Pareto)")]
    for arm, fam, lab in series:
        xs, ys, lo, hi = [], [], [], []
        for u in ratios:
            tag = f"u{rl[u]}_{fam}_{arm}" if fam else f"u{rl[u]}_{arm}"
            c = cell("B2", tag)
            if c is None:
                continue
            xs.append(u)
            ys.append(pct(c.acc_final_mean))
            lo.append(pct(c.acc_final_lo))
            hi.append(pct(c.acc_final_hi))
        if not xs:
            continue
        col = GREEN if fam == "linear" else ARM[arm][1]
        ls = "--" if (fam == "linear" and arm != "none") else ("-" if fam else ARM[arm][2])
        mk = "s" if fam == "linear" else ARM[arm][3]
        b.fill_between(xs, lo, hi, color=col, alpha=0.15, lw=0)
        b.plot(xs, ys, color=col, ls=ls, marker=mk, ms=3.5, mec=SURF, mew=0.4, label=lab)
    b.set_xscale("log", base=2)
    b.set_xticks(ratios, ["1/8", "1/4", "1/2", "1"])
    b.minorticks_off()
    b.set_xlabel("uplink / downlink rate ratio (downlink 2.4 kbps)")
    b.set_ylim(0, 100)
    b.set_title("(b) Uplink assumption (B2)", loc="left")
    if not b.lines:
        pending(b)
    b.legend(loc="lower right", fontsize=5.5)
    save(fig, "fig06_regime_map")


# ----------------------------------------------------------------------------- F7 model-fits-window

def fig_fits_window():
    fig, axs = plt.subplots(1, 2, figsize=(FULL_W, 2.3), gridspec_kw={"wspace": 0.22})
    cap_kib = 2400 * 0.25 * (360 - 10) / 8 / 1024
    panels = (("E5c", "EuroSAT (10 classes)", [("linear", None), ("mlp", 19500), ("kan", 19500), ("qikan", 19500),
                                                ("mlp", 80000), ("kan", 80000), ("qikan", 80000)]),
              ("D", "RESISC45 (45 classes)", [("linear", None), ("mlp", None), ("qikan", None)]))
    for ax, (g, title, heads) in zip(axs, panels):
        any_ = False
        labels = []   # (x, y, text) — nhãn một lần mỗi head, giãn dọc để không chồng
        for fam, bud in heads:
            for arm, off in (("none", -0.02), ("wa", 0.0), ("wa_ext", 0.02)):
                tag = f"{fam}_b{bud}_{arm}" if bud else f"{fam}_{arm}"
                c = cell(g, tag)
                if c is None:
                    continue
                kib = (4 * _params(g, tag) + 12) / 1024
                x = kib * (1 + off)
                y, lo, hi = pct(c.acc_final_mean), pct(c.acc_final_lo), pct(c.acc_final_hi)
                col = FAMILY[fam][1] if arm != "none" else NEUTRAL
                mk = {"none": "x", "wa": "o", "wa_ext": "D"}[arm]
                ax.errorbar(x, y, yerr=[[y - lo], [hi - y]], fmt=mk, color=col, mfc=col if arm != "wa" else SURF,
                            mec=col, ms=4, elinewidth=0.8, capsize=1.5, zorder=3)
                if arm == "wa_ext" or (arm == "none" and fam == "linear" and cell(g, tag.replace("_none", "_wa_ext")) is None):
                    short = {"qikan": "QI-KAN", "kan": "KAN"}.get(fam, FAMILY[fam][0])
                    labels.append((x, y, f"{short} {_params(g, tag)/1000:.1f}k"))
                any_ = True
        placed: list = []
        for x, y, t in sorted(labels, key=lambda z: -z[1]):
            ly = y
            for px, py in placed:
                if abs(np.log10(px) - np.log10(x)) < 0.15 and abs(py - ly) < 6:
                    ly = py - 6
            placed.append((x, ly))
            ax.annotate(t, (x, y), xytext=(x * 1.12, ly + 1.5), textcoords="data", fontsize=5.5, color=INK2,
                        va="center", arrowprops=dict(arrowstyle="-", color=GRID, lw=0.5) if abs(ly - y) > 2 else None)
        ax.axvline(cap_kib, color=INK2, lw=0.7)
        ax.axvspan(1, cap_kib, color=AQUA, alpha=0.07, lw=0)
        ax.text(cap_kib, 3, " median uplink window\n (2.4 kbps / 4)", fontsize=5.5, color=INK2, va="bottom")
        ax.set_xscale("log")
        ax.set_xlim(12, 700)
        ax.set_xticks([20, 50, 100, 200, 500], ["20", "50", "100", "200", "500"])
        ax.minorticks_off()
        ax.set_ylim(0, 100)
        ax.set_xlabel("fp32 size of one model update (KiB, log)")
        ax.set_title(f"{'(a)' if g == 'E5c' else '(b)'} {title}", loc="left")
        if not any_:
            pending(ax)
    axs[0].set_ylabel("acc@7d (%)")
    for mk, lab, mfc in (("x", "no compression", NEUTRAL), ("o", "window-aware, prereg. ladder", SURF),
                         ("D", "window-aware, Pareto ladder", INK2)):
        axs[1].plot([], [], mk, color=INK2, mfc=mfc, label=lab)
    axs[1].legend(loc="lower right", fontsize=5.5)
    save(fig, "fig07_model_fits_window")


def _params(g, tag):
    h = hsh(g, tag)
    r = MET[MET.cfg_hash == h]
    if len(r) and "n_params" in r and r.n_params.notna().any():
        return int(r.n_params.dropna().iloc[0])
    run = PLAN["cfgs"][h]
    from src.models.budget import match  # noqa: WPS433
    return match(run["family"], run["budget"], n_classes=45 if "resisc" in run["features"] else 10)["params"]


# ----------------------------------------------------------------------------- F8 độ vững

def fig_robustness():
    fig, axs = plt.subplots(2, 2, figsize=(FULL_W, 4.3), gridspec_kw={"wspace": 0.42, "hspace": 0.75})
    # (a) margin × σ
    a = axs[0, 0]
    margins, sig = [0, 0.1, 0.2], [0, 15, 30, 60]
    M = np.full((len(margins), len(sig)), np.nan)
    for i, mg in enumerate(margins):
        for j, s in enumerate(sig):
            c = cell("C3", f"wa_m{str(mg).replace('.', 'p') if mg else '0'}_n{s}")
            if c is not None:
                M[i, j] = pct(c.acc_final_mean)
    if np.isfinite(M).any():
        from matplotlib.colors import LinearSegmentedColormap
        cmap = LinearSegmentedColormap.from_list("seqblue", ["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])
        im = a.imshow(M, cmap=cmap, aspect="auto", vmin=np.nanmin(M) - 2, vmax=np.nanmax(M))
        for i in range(len(margins)):
            for j in range(len(sig)):
                if np.isfinite(M[i, j]):
                    a.text(j, i, f"{M[i, j]:.1f}", ha="center", va="center", fontsize=6.5,
                           color=SURF if M[i, j] > np.nanmean(M) else INK)
        a.set_xticks(range(len(sig)), [f"{s}" for s in sig])
        a.set_yticks(range(len(margins)), [f"{int(m*100)}%" for m in margins])
        a.set_xlabel("window-length prediction error σ (s)")
        a.set_ylabel("safety margin")
        a.grid(False)
        fig.colorbar(im, ax=a, fraction=0.046, pad=0.03).set_label("acc@7d (%)")
    else:
        pending(a)
    a.set_title("(a) Prediction error × margin (C3, WA prereg.)", loc="left")
    # (b) non-IID
    b = axs[0, 1]
    levels = [("a0p1", "α=0.1"), ("a0p5", "α=0.5"), ("a1", "α=1"), ("ainf", "IID"), ("geo", "geo")]
    arms = ["wa", "wa_ext", "q8", "tk20", "none"]
    for k, arm in enumerate(arms):
        for i, (lv, _) in enumerate(levels):
            errdot(b, i, cell("E4", f"{lv}_{arm}"), "acc_final", arm, dx=(k - 2) * 0.13,
                   label=ARM[arm][0] if i == 0 else None)
    b.set_xticks(range(len(levels)), [l for _, l in levels])
    b.set_ylabel("acc@7d (%)")
    b.set_ylim(0, 100)
    b.set_title("(b) Label skew (E4)", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=5.5, ncol=3)
    if not b.lines and not b.collections:
        pending(b)
    # (c) hình học
    c = axs[1, 0]
    geos = [("Pwalker", "Walker 4×5"), ("gssvalbard+punta_arenas", "2 stations"), ("gssvalbard", "1 station")]
    arms = ["wa", "wa_ext", "q8", "q4", "perm", "none"]
    for k, arm in enumerate(arms):
        for i, (gk, _) in enumerate(geos):
            errdot(c, i, cell("C1", f"{gk}_{arm}"), "acc_final", arm, dx=(k - 2.5) * 0.12,
                   label=ARM[arm][0] if i == 0 else None)
        ref = {"wa_ext": cell("A1", "r2400_wa_ext"), "q4": cell("B1", "r2400_q4")}.get(arm) \
            if arm in ("wa_ext", "q4") else cell("E3", f"{arm}_r2400")
        errdot(c, -1, ref, "acc_final", arm, dx=(k - 2.5) * 0.12)
    c.set_xticks([-1, 0, 1, 2], ["Planet, 4 stations"] + [l for _, l in geos], fontsize=6)
    c.set_ylabel("acc@7d (%)")
    c.set_ylim(0, 100)
    c.set_title("(c) Geometry (C1)", loc="left")
    c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=5.5, ncol=3)
    # (d) FedBuff K + staleness
    d = axs[1, 1]
    for k, arm in enumerate(("wa", "wa_ext", "q8")):
        for i, tag in enumerate(("K2", "K4", "K8", "swnone")):
            errdot(d, i, cell("C2", f"{tag}_{arm}"), "acc_final", arm, dx=(k - 1) * 0.15,
                   label=ARM[arm][0] if i == 0 else None)
    d.set_xticks(range(4), ["K = 2", "K = 4", "K = 8", "K = 4, no\nstaleness weight"], fontsize=6)
    d.set_ylabel("acc@7d (%)")
    d.set_title("(d) FedBuff buffer and staleness (C2)", loc="left")
    d.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=5.5, ncol=3)
    save(fig, "fig08_robustness")


# ----------------------------------------------------------------------------- F9 horizon 14 ngày

def fig_horizon():
    fig, ax = plt.subplots(figsize=(COL_W, 2.5))
    for arm in ("none", "perm", "q4", "q8", "wa", "wa_ext"):
        band = curve_band("C4", f"{arm}", smooth_h=6)
        if band is None:
            continue
        t, mu, lo, hi, n = band
        lab, col, ls, _ = ARM[arm]
        ax.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
        ax.plot(t, mu, color=col, ls=ls, lw=1.0, label=lab)
    if not ax.lines:
        pending(ax)
    ax.axvline(7, color=INK2, lw=0.6)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 100)
    ax.set_xlabel("time (days)")
    ax.set_ylabel("test accuracy (%)")
    ax.text(7, 101, "7 d", ha="center", va="bottom", fontsize=6, color=INK2)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=5.5, ncol=2, columnspacing=0.8)
    save(fig, "fig09_horizon_14d")


# ----------------------------------------------------------------------------- F10 tập trung (C2 âm)

def fig_central():
    fig, axs = plt.subplots(1, 3, figsize=(FULL_W, 2.1), gridspec_kw={"wspace": 0.32})
    for ax, (g, title, buds) in zip(axs[:2], (("E1", "(a) EuroSAT", (19500, 80000, 320000)),
                                              ("D-E1", "(b) RESISC45", (25000, 80000, 320000)))):
        for fam in ("linear", "mlp", "kan", "qikan"):
            xs, ys, lo, hi = [], [], [], []
            for b in ((None,) if fam == "linear" else buds):
                c = cell(g, "linear" if fam == "linear" else f"{fam}_b{b}")
                if c is None:
                    continue
                xs.append(c.params_mean / 1000)
                ys.append(pct(c.test_acc_mean))
                lo.append(pct(c.test_acc_lo))
                hi.append(pct(c.test_acc_hi))
            if not xs:
                continue
            lab, col, mk = FAMILY[fam]
            ax.errorbar(xs, ys, yerr=[np.subtract(ys, lo), np.subtract(hi, ys)], color=col, marker=mk, ms=4,
                        lw=1.0, capsize=1.5, label=lab, mec=SURF, mew=0.4)
        ax.set_xscale("log")
        lo_x, hi_x = ax.get_xlim()
        tk = [t for t in ((5, 10, 20, 50, 100, 200, 500) if lo_x <= 20 else (25, 50, 100, 200, 500))
              if lo_x <= t <= hi_x]
        ax.set_xticks(tk, [str(t) for t in tk])
        ax.minorticks_off()
        ax.set_xlabel("trainable parameters (thousands, log)")
        ax.set_title(title + ", centralised", loc="left")
        if not ax.lines:
            pending(ax)
    axs[0].set_ylabel("test accuracy (%)")
    axs[0].legend(loc="lower right", fontsize=5.5)
    c = axs[2]
    for fam in ("linear", "mlp", "kan", "qikan"):
        xs, ys, lo, hi = [], [], [], []
        for lr in (0.0003, 0.001, 0.003):
            r = cell("E1b", f"{fam}_lr{str(lr).replace('.', 'p')}")
            if r is None:
                continue
            xs.append(lr)
            ys.append(pct(r.test_acc_mean))
            lo.append(pct(r.test_acc_lo))
            hi.append(pct(r.test_acc_hi))
        if xs:
            lab, col, mk = FAMILY[fam]
            c.errorbar(xs, ys, yerr=[np.subtract(ys, lo), np.subtract(hi, ys)], color=col, marker=mk, ms=4, lw=1.0,
                       capsize=1.5, label=lab, mec=SURF, mew=0.4)
    c.set_xscale("log")
    c.set_xticks([0.0003, 0.001, 0.003], ["3e-4", "1e-3", "3e-3"])
    c.minorticks_off()
    c.set_xlabel("Adam learning rate (19.5k budget)")
    c.set_title("(c) Learning-rate sweep (E1b)", loc="left")
    if not c.lines:
        pending(c)
    save(fig, "fig10_centralised_heads")


# ----------------------------------------------------------------------------- F11 seed / tất định

def fig_seeds():
    fig, ax = plt.subplots(figsize=(COL_W, 2.0))
    arms = ["wa", "wa_ext", "q8", "q4", "perm"]
    rng = np.random.default_rng(0)
    for i, arm in enumerate(arms):
        tag = f"{arm}_r2400" if arm in ("wa", "q8", "perm") else f"r2400_{arm}"
        g = "E3" if arm in ("wa", "q8", "perm") else "A1"
        try:
            h = hsh(g, tag)
        except KeyError:
            continue
        v = MET[(MET.cfg_hash == h) & (MET.seed < 16)].acc_final.to_numpy() * 100
        if not len(v):
            continue
        col = ARM[arm][1]
        ax.scatter(i + rng.uniform(-0.12, 0.12, len(v)), v, s=9, color=col, edgecolor=SURF, lw=0.4, zorder=3)
        ax.plot([i - 0.25, i + 0.25], [v.mean()] * 2, color=INK, lw=1.0)
    ax.set_xticks(range(len(arms)), [ARM[a][0].replace("Window-aware ", "WA\n").replace("Permuted-schedule control",
                                                                                         "Permuted") for a in arms],
                  fontsize=6)
    ax.set_ylabel("acc@7d (%), one dot per seed")
    ax.set_title("Seed spread at 2.4 kbps (n = 16)", loc="left")
    save(fig, "fig11_seed_spread")


# ----------------------------------------------------------------------------- F12 độ nhạy EF (Amendment 5)

def _cell_h(h: str) -> pd.Series | None:
    # chỉ dòng của wave ≤ 5 (seed 0–15); nhóm G (wave 6, seed 16–31) dùng chung cfg_hash
    r = CELLS[(CELLS.cfg_hash == h) & (CELLS.n > 0) & (CELLS.wave <= 5)]
    return None if not len(r) else r.iloc[0]


def fig_ef_correction():
    p = J / "stats" / "sensitivity_F.json"
    if not p.exists():
        return
    S = json.loads(p.read_text(encoding="utf-8")).get("ef_modes")
    if not S:
        return
    fig, axs = plt.subplots(1, 3, figsize=(FULL_W, 2.5), gridspec_kw={"wspace": 0.12})
    arms = ["wa", "wa_ext", "perm", "q8", "q4", "tk20", "tk5"]
    y = np.arange(len(arms))[::-1]
    modes = (("both", 0.22, "open"), ("client", 0.0, "fill"), ("none", -0.22, "x"))
    panels = ((axs[0], "eurosat_r2400", "acc_final", "(a) EuroSAT, acc@7d"),
              (axs[1], "eurosat_r2400", "acc_auc_norm", "(b) EuroSAT, normalised AUC"),
              (axs[2], "resisc45_qikan", "acc_final", "(c) RESISC45, acc@7d"))
    for ax, pre, mt, title in panels:
        for yi, a in zip(y, arms):
            m = S.get(f"{pre}_{a}")
            if not m:
                continue
            col, mk = ARM[a][1], ARM[a][3]
            for mode, dy, sty in modes:
                r = _cell_h(m[mode]["cfg_hash"])
                if r is None or pd.isna(r.get(f"{mt}_mean")):
                    continue
                v, lo, hi = pct(r[f"{mt}_mean"]), pct(r[f"{mt}_lo"]), pct(r[f"{mt}_hi"])
                ax.plot([lo, hi], [yi + dy] * 2, color=col, lw=0.9)
                if sty == "x":
                    ax.plot(v, yi + dy, "x", color=col, ms=4, mew=1.1)
                else:
                    ax.plot(v, yi + dy, mk, color=col, mfc=col if sty == "fill" else SURF, mec=col, ms=4, mew=0.9)
        ax.set_xlim(0, 100)
        ax.set_ylim(-0.6, len(arms) - 0.4)
        ax.set_title(title, loc="left")
        ax.set_xlabel(("acc@7d" if mt == "acc_final" else "normalised AUC") + " (%)")
        ax.grid(axis="y", visible=False)
        ax.set_yticks(y, [ARM[a][0].replace("Window-aware ", "WA ").replace("-schedule control", "")
                          for a in arms] if ax is axs[0] else [""] * len(arms), fontsize=6)
    for mode, lab, kw in (("both", "EF both sides (preregistered; server residual counted twice)",
                           dict(marker="o", mfc=SURF)),
                          ("client", "EF client only (correct design)", dict(marker="o")),
                          ("none", "no EF", dict(marker="x"))):
        axs[1].plot([], [], ls="none", color=INK2, mec=INK2, ms=4, label=lab, **kw)
    axs[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=3, fontsize=5.5, columnspacing=1.0)
    save(fig, "fig12_ef_correction")


def main():
    for f in (fig_geometry, fig_time, fig_forest, fig_mechanism, fig_regime, fig_fits_window, fig_robustness,
              fig_horizon, fig_central, fig_seeds, fig_ef_correction):
        try:
            f()
        except Exception as e:  # một hình hỏng không chặn các hình khác; in rõ để sửa
            import traceback
            print(f"[FAIL] {f.__name__}: {type(e).__name__}: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    main()
