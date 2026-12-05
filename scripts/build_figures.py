"""Sinh hình paper TỪ results/*/curves — không vẽ số tay.

    python scripts/build_figures.py

  paper/figures/fig_e3_time.pdf   accuracy theo ngày mô phỏng, 4 panel = 4 rate (small multiples, một trục y chung)
  paper/figures/fig_e3_bytes.pdf  accuracy theo MB truyền luỹ kế, rate quyết định 2,4 kbps
  paper/figures/fig_e0_pass.pdf   phân bố độ dài pass (Planet vs Walker)

Màu theo palette tham chiếu (dataviz skill, light): tối đa 3 series màu + 1 xám
trung tính cho "No compression"; legend luôn có + nhãn trực tiếp cuối đường.
Dải = min–max qua seed (không phải CI), đường = trung bình theo seed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import matplotlib

# matplotlib nhúng CreationDate vào PDF -> sinh lại cùng dữ liệu vẫn ra file khác
# byte, làm `git status` bẩn và không kiểm được tính tái lập. Ghim mốc thời gian.
os.environ.setdefault("SOURCE_DATE_EPOCH", "0")

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = Path(os.environ.get("P5_RESULTS", ROOT / "results"))
OUT = Path(os.environ.get("P5_FIGURES", ROOT / "paper" / "figures"))

# Khối chữ Springer LNCS (llncs) rộng 12,2 cm. Hình nhiều panel vẽ đúng bề rộng
# này để chèn tỉ lệ 1:1; hình đơn giữ 3,4 in và chèn ở 0,7\textwidth (~1:1).
LNCS_TEXTWIDTH_IN = 12.2 / 2.54

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e6e5e0"
SERIES = {  # vai trò -> (nhãn, màu). Thứ tự slot cố định: blue, orange, aqua
    "window_aware": ("Window-aware (C1)", "#2a78d6"),
    "permuted": ("Permuted-schedule control", "#eb6834"),
    "best_fixed": ("Best fixed level", "#1baf7a"),
    "none_drop": ("No compression", "#8f8e89"),
}

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
    "lines.linewidth": 1.4, "savefig.dpi": 300, "savefig.bbox": "tight",
})


def load_curves(exp: str) -> pd.DataFrame | None:
    d = RES / exp / "curves"
    if not d.exists():
        return None
    rows = []
    for js in sorted(d.glob("*.json")):
        meta = json.loads(js.read_text(encoding="utf-8"))
        c = pd.read_csv(js.with_suffix(".csv"))
        for k in ("scheduler", "rate_down_bps", "seed", "duration_noise_s", "synthetic"):
            c[k] = meta.get(k)
        rows.append(c)
    return pd.concat(rows, ignore_index=True) if rows else None


def best_fixed(cur: pd.DataFrame) -> str | None:
    fin = cur[cur.t_s == cur.t_s.max()]
    fx = fin[fin.scheduler.str.startswith("fixed_")].groupby("scheduler").acc.mean()
    return fx.idxmax() if len(fx) else None


def _band(ax, g: pd.DataFrame, x: str, label: str, color: str, xscale=1.0, smooth_h: int = 6):
    """Nền mờ = trung bình theo seed ở từng mốc giờ; đường đậm = trung bình trượt
    `smooth_h` giờ của chính chuỗi đó (chỉ để đọc được, không thay số)."""
    piv = g.pivot_table(index=x, columns="seed", values="acc")
    xs = piv.index.to_numpy() * xscale
    mean = piv.mean(1) * 100
    ax.plot(xs, mean, color=color, linewidth=0.5, alpha=0.30)
    ax.plot(xs, mean.rolling(smooth_h, center=True, min_periods=1).mean(), color=color, label=label)
    return xs[-1], float(mean.iloc[-1])


def fig_e3_time(cur: pd.DataFrame) -> None:
    cur = cur[cur.duration_noise_s.fillna(0) == 0]
    rates = sorted(cur.rate_down_bps.unique())
    fig, axes = plt.subplots(1, len(rates), figsize=(LNCS_TEXTWIDTH_IN, 2.0), sharey=True)
    axes = np.atleast_1d(axes)
    for i, (ax, r) in enumerate(zip(axes, rates)):
        sub = cur[cur.rate_down_bps == r]
        bf = best_fixed(sub)
        for role in ("none_drop", "best_fixed", "permuted", "window_aware"):
            sched = bf if role == "best_fixed" else role
            g = sub[sub.scheduler == sched]
            if sched is None or not len(g):
                continue
            label, color = SERIES[role]
            if role == "best_fixed":
                nice = sched.removeprefix("fixed_").replace("_", " ")
                ax.text(0.03, 0.965, f"best fixed: {nice}", transform=ax.transAxes,
                        fontsize=6, color=color, va="top")
            _band(ax, g.assign(t_d=g.t_s / 86400), "t_d", label, color)
        # panel chỉ rộng ~1,1 in ở khổ LNCS: nhãn dài chồng lên panel bên cạnh,
        # nên tiêu đề chỉ ghi rate (caption nói rõ là downlink, thời gian mô phỏng)
        ax.set_title(f"{r/1000:g} kbps", color=INK, fontsize=8)
        ax.set_xlabel("time (days)")
        ax.set_ylim(0, 100)
        ax.set_xticks([0, 2, 4, 6])
    axes[0].set_ylabel("test accuracy (%)")
    # legend chung dưới hàng panel: đặt trong panel nào cũng đè lên đường cong ở
    # ít nhất một rate, vì bốn panel có hình dạng khác hẳn nhau.
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=len(l),
               fontsize=6, handlelength=1.4, columnspacing=1.4)
    fig.subplots_adjust(wspace=0.08)
    fig.savefig(OUT / "fig_e3_time.pdf"); fig.savefig(OUT / "fig_e3_time.png")
    plt.close(fig)


def fig_e3_bytes(cur: pd.DataFrame, rate: int = 2400) -> None:
    sub = cur[(cur.rate_down_bps == rate) & (cur.duration_noise_s.fillna(0) == 0)]
    if not len(sub):
        return
    bf = best_fixed(sub)
    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    for role in ("none_drop", "best_fixed", "permuted", "window_aware"):
        sched = bf if role == "best_fixed" else role
        g = sub[sub.scheduler == sched]
        if sched is None or not len(g):
            continue
        label, color = SERIES[role]
        # trục x = MB luỹ kế trung bình qua seed tại từng mốc giờ (byte khác nhau giữa seed)
        m = g.groupby("t_s").agg(mb=("bytes_total", "mean"), acc=("acc", "mean"),
                                 lo=("acc", "min"), hi=("acc", "max")).reset_index()
        ax.fill_between(m.mb / 1e6, m.lo * 100, m.hi * 100, color=color, alpha=0.15, linewidth=0)
        ax.plot(m.mb / 1e6, m.acc * 100, color=color,
                label=f"Best fixed ({sched.removeprefix('fixed_')})" if role == "best_fixed" else label)
    ax.set_xlabel("cumulative bytes transmitted (MB, up + down)")
    ax.set_ylabel("test accuracy (%)")
    ax.legend(loc="lower right", fontsize=6)
    fig.savefig(OUT / "fig_e3_bytes.pdf"); fig.savefig(OUT / "fig_e3_bytes.png")
    plt.close(fig)


def fig_e0() -> None:
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    for tag, color in (("planet", SERIES["window_aware"][1]), ("walker", SERIES["permuted"][1])):
        p = RES / "e0_orbit" / f"passes_{tag}.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p).duration_s
        ax.hist(d, bins=np.arange(0, 510, 15), histtype="step", color=color, linewidth=1.4,
                label=f"{'Planet (20 Flock, TLE)' if tag == 'planet' else 'Walker-Star 4×5, 550 km'}: median {np.median(d):.0f} s")
    ax.set_xlabel("pass duration (s), elevation ≥ 10°")
    ax.set_ylabel("passes / 7 days")
    ax.legend(fontsize=6)
    fig.savefig(OUT / "fig_e0_pass.pdf"); fig.savefig(OUT / "fig_e0_pass.png")
    plt.close(fig)


FAM_LABEL = {"linear": "Linear", "mlp": "MLP", "kan": "KAN", "qikan": "QI-KAN"}


def fig_e5c() -> None:
    """Payload của một bản cập nhật so với dung lượng cửa sổ uplink trung vị.

    Thông điệp "model-fits-window": họ head duy nhất nằm BÊN TRÁI đường cap
    cũng là họ đạt accuracy cao nhất, và ở đó nén gần như không còn tác dụng.
    """
    p, capf = RES / "stats" / "e5_family.csv", RES / "e0_orbit" / "capacity_table.csv"
    if not (p.exists() and capf.exists()):
        print("[skip] e5c: thiếu e5_family.csv hoặc capacity_table.csv")
        return
    s = pd.read_csv(p)
    # KiB (1024 B) cho khớp \capUpMedianKiB trong văn bản; trước đây trục là KB (1000 B) => lẫn đơn vị
    cap_kb = float(pd.read_csv(capf).query("rate_down_bps == 2400").cap_up_median_B.iloc[0]) / 1024

    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    ax.axvspan(1, cap_kb, color=SERIES["best_fixed"][1], alpha=0.08, linewidth=0)
    ax.axvline(cap_kb, color=INK2, linestyle="--", linewidth=0.9)
    ax.text(cap_kb * 1.06, 55, f"median uplink window, {cap_kb:.1f} KiB", fontsize=5.5, color=INK2,
            ha="left", va="center", rotation=90)
    for sched, marker in (("none_drop", "o"), ("window_aware", "^")):
        g = s[s.scheduler == sched].sort_values("bytes_fp32")
        color = SERIES["none_drop" if sched == "none_drop" else "window_aware"][1]
        ax.errorbar(g.bytes_fp32 / 1024, g.acc_final_mean * 100, yerr=g.acc_final_std * 100,
                    fmt=marker, color=color, markersize=4, linewidth=0, elinewidth=0.8,
                    capsize=2, label="No compression" if sched == "none_drop" else "Window-aware (C1)")
    for _, r in s[s.scheduler == "window_aware"].iterrows():
        fits = r.bytes_fp32 / 1024 < cap_kb  # nhãn xuống dưới để không đè đường cap
        n_params = (r.bytes_fp32 - 12) / 4   # số tham số THẬT (payload fp32 trừ header 12 B), không phải ngân sách
        # trong dải tô (lọt cửa sổ): hai dòng, căn giữa, để không đè đường cap
        ax.annotate(f"{FAM_LABEL.get(r.family, r.family)}{chr(10) if fits else ' '}{n_params/1000:.1f}k",
                    (r.bytes_fp32 / 1024, r.acc_final_mean * 100), textcoords="offset points",
                    xytext=(0, -9) if fits else (5, 2), ha="center" if fits else "left",
                    va="top" if fits else "baseline", fontsize=5.5, color=INK2)
    ax.set_xscale("log")
    ax.set_xticks([20, 50, 100, 200, 400])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlim(13, 600)
    ax.set_xlabel("fp32 size of one model update (KiB, log scale)")
    ax.set_ylabel("test accuracy (%)")
    ax.set_ylim(0, 100)
    # góc dưới bên phải dải tô: vùng duy nhất không có điểm lẫn nhãn
    ax.legend(loc="lower left", bbox_to_anchor=(0.17, 0.02), fontsize=6)
    fig.savefig(OUT / "fig_e5c.pdf"); fig.savefig(OUT / "fig_e5c.png")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_e0()
    fig_e5c()
    cur = load_curves("e3_sched")
    if cur is None:
        print("[skip] e3_sched: chưa có curves")
    else:
        fig_e3_time(cur)
        fig_e3_bytes(cur)
    print(f"[ok  ] {sorted(p.name for p in OUT.glob('*.pdf'))}")


if __name__ == "__main__":
    main()
