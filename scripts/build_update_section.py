"""Sinh phần dữ liệu cho mục cập nhật (16 seed + ablation + trade-off) của bài hội nghị.

    python scripts/build_update_section.py

Bài hội nghị (`paper/main.tex`) giữ nguyên phần cũ; mục mới `sec:rerun` đọc số từ
chiến dịch journal đã chạy xong. Script này KHÔNG tính lại thống kê: nó chỉ chuyển
kết quả đã sinh và đã commit sang khổ LNCS.

Đầu vào (đã commit):
  journal/tables/paper_macros.tex   (scripts/paper_macros_journal.py)
  journal/tables/macros.tex         (scripts/build_tables_journal.py)
  results/j/stats/confirmatory.json (scripts/run_stats_journal.py)
  paper/tables/macros.tex           (chỉ để kiểm tra trùng tên)

Đầu ra:
  paper/tables/macros_update.tex        mọi macro journal, đổi tên với tiền tố `rr`
                                        (\\accWa -> \\rrAccWa), tránh 11 tên trùng với
                                        macro của bài (vd. accWaExt 88.69 vs 88.8)
  paper/tables/tab_update_verdicts.tex  đối chiếu kết luận của bài với lượt chạy lại
  paper/tables/tab_update_tradeoffs.tex trade-off của phương pháp
  paper/figures/fig_update_a7.pdf/.png  forest plot Amendment 7 (seed 16-31, EF client)

Ô số trong bảng là lời gọi macro (của bài hoặc `rr*`), không có số gõ tay.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import matplotlib

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
JTAB = ROOT / "journal" / "tables"
SRC_MACROS = [JTAB / "paper_macros.tex", JTAB / "macros.tex"]
PAPER_MACROS = ROOT / "paper" / "tables" / "macros.tex"
CONF = ROOT / "results" / "j" / "stats" / "confirmatory.json"
OUT_TAB = Path(os.environ.get("P5_PAPER_TAB", ROOT / "paper" / "tables"))
OUT_FIG = Path(os.environ.get("P5_PAPER_FIG", ROOT / "paper" / "figures"))
PREFIX = "rr"

# Cùng khổ và palette với scripts/build_figures.py (hình của bài hội nghị).
LNCS_TEXTWIDTH_IN = 12.2 / 2.54
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e6e5e0"
C_PRE, C_PAR = "#2a78d6", "#1baf7a"  # thang prereg / Pareto (validate_palette: PASS)
plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
    "lines.linewidth": 1.4, "savefig.dpi": 300, "savefig.bbox": "tight",
    "pdf.fonttype": 42,
})


# ---------------------------------------------------------------- macro
def _read_group(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{' -> (nội dung trong cặp ngoặc khớp, chỉ số sau '}')."""
    assert s[i] == "{", s[i:i + 20]
    depth, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError("ngoặc không khớp")


def parse_macros(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    out: dict[str, str] = {}
    for m in re.finditer(r"\\(newcommand|providecommand)\{\\([A-Za-z]+)\}", text):
        if m.group(1) == "providecommand":  # \pend: chỉ là helper hiển thị ô chưa có dữ liệu
            continue
        i = m.end()
        if text[i] == "[":  # macro có tham số: không dùng trong văn xuôi bài này
            continue
        val, _ = _read_group(text, i)
        out.setdefault(m.group(2), val)
    return out


def rr(name: str) -> str:
    return PREFIX + name[0].upper() + name[1:]


def sha12(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "?"


def build_macros() -> dict[str, str]:
    src: dict[str, str] = {}
    for p in SRC_MACROS:
        for k, v in parse_macros(p).items():
            src.setdefault(k, v)
    if not src:
        raise SystemExit("Không đọc được macro journal nào")
    paper = set(parse_macros(PAPER_MACROS))
    names = set(src)
    out: dict[str, str] = {}
    for k, v in src.items():
        if "\\pend" in v:
            raise SystemExit(f"Macro {k} còn \\pend (ô chưa có dữ liệu): {v}")
        # macro journal gọi macro journal khác -> đổi tên theo
        v = re.sub(r"\\([A-Za-z]+)", lambda m: "\\" + rr(m.group(1)) if m.group(1) in names else m.group(0), v)
        n = rr(k)
        if n in paper:
            raise SystemExit(f"Tên {n} trùng macro của bài")
        out[n] = v
    hdr = [
        "% SINH TỰ ĐỘNG bởi scripts/build_update_section.py -- KHÔNG sửa tay.",
        "% Macro của chiến dịch chạy lại (16 seed + ablation), đổi tên với tiền tố `rr`",
        "% để không đụng macro của phần cũ (tables/macros.tex).",
        f"% Nguồn: journal/tables/paper_macros.tex sha12 {sha12(SRC_MACROS[0])}, "
        f"journal/tables/macros.tex sha12 {sha12(SRC_MACROS[1])}; commit {git_head()}.",
    ]
    body = [f"\\newcommand{{\\{n}}}{{{v}}}" for n, v in sorted(out.items())]
    (OUT_TAB / "macros_update.tex").write_text("\n".join(hdr + body) + "\n", encoding="utf-8")
    return out


# ---------------------------------------------------------------- bảng
def _check_used(tex: str, defined: set[str], where: str) -> None:
    for n in re.findall(r"\\(" + PREFIX + r"[A-Z][A-Za-z]*)", tex):
        if n not in defined:
            raise SystemExit(f"{where}: dùng \\{n} nhưng macro không tồn tại")


M = r"\ensuremath{-}"  # dấu trừ trước một macro độ lớn (…Mag)
PH = r"$p_{\mathrm{Holm}}$"

VERDICT_ROWS = [
    # (kết luận ở phần cũ, số ở phần cũ, số ở lượt chạy lại, trạng thái)
    (r"H1a, primary: window-aware above fixed 8-bit at day~7 (Sect.~\ref{sec:h1})",
     r"\dAccFixedQEight{}, " + PH + r"$=$\pHolmFixedQEight{}",
     r"\rrROneAaccD{} \rrROneAaccCI{}, " + PH + r"$=$\rrROneAaccP{}; client EF: " + M + r"\rrFcWaVsQEightMag{}",
     r"Gain not reproduced; verdict kept"),
    (r"H1a, co-primary: AUC against fixed 8-bit",
     r"\dAucFixedQEight{}",
     M + r"\rrROneAaucMag{}, " + PH + r"$=$\rrROneAaucP{}",
     r"Kept"),
    (r"H1b: window-aware above the permuted control (day~7 / AUC)",
     r"\dAccPermuted{} / \dAucPermuted{}",
     r"prereg.\ design \rrROneBaccD{} / $+$\rrROneBaucMag{}; client EF \rrASixROneBD{} / " + M
     + r"\rrASixROneBAucMag{}; fresh seeds \rrASevROneBD{} / \rrASevROneBAucD{}",
     r"Changed: holds at day~7 only"),
    (r"Linear head above every scheduler and every larger head (Sect.~\ref{sec:e5c})",
     r"\accLinearWa{}\,\%",
     r"linear \rrAccHLinNone{}\,\% uncompressed; MLP with Pareto ladder \rrAccHMlpWaExt{}\,\%, but "
     + M + r"\rrMlpVsLinAucMag{} AUC; on RESISC45 the linear update does not fit",
     r"Changed: the compressed update must fit"),
    (r"QI-KAN below MLP, centralised, 19.5k (Sect.~\ref{sec:c2})",
     r"\accQikanCentral{} vs \accMlpCentral{}\,\%",
     r"\rrCenEuQkSmall{} vs \rrCenEuMlpSmall{}\,\%; with one frequency \rrCenNfOne{}\,\%",
     r"Kept"),
    (r"Top-$k$ divergence caused by the server-side EF residual (Sect.~\ref{sec:limits})",
     r"stated",
     r"top-20\,\%: \rrAccEfBothTkTwenty{}\,\% with EF on both sides, \rrAccEfNoneTkTwenty{}\,\% without; "
     r"the residual raised window-aware by \rrEfInflateMag{} points",
     r"Kept, now measured"),
    (r"60\,s window error degrades window-aware; a 10\,\% margin recovers it",
     r"\accWaNoiseSixty{} / \accWaMarginNoiseSixty{}\,\%",
     r"\rrAccCThreeWaLo{}--\rrAccCThreeWaHi{}\,\% for every $\sigma \le 60$\,s and margin 0--20\,\%",
     r"Changed: no degradation"),
    (r"At 1.2\,kbps the preregistered ladder does better (Sect.~\ref{sec:e6})",
     r"\accWaExtLowRate{} vs \accFixedQFourLowRate{}\,\%",
     r"client EF: window-aware \rrAccFcLowWa{}\,\%, fixed 4-bit \rrAccFcLowQFour{}\,\%, "
     r"top-5\,\% \rrAccFcLowTkFive{}\,\%",
     r"Refuted (EF defect)"),
    (r"Seed noise floor $2\sigma$ (Sect.~\ref{sec:setup})",
     r"\seedFloorTwoSigma{} (\nSeedsFloor{} seeds)",
     r"\rrFloorTwoSigma{} (\rrNSeeds{} seeds)",
     r"Updated"),
]

TRADEOFF_ROWS = [
    # (trade-off, bằng chứng, nên chọn)
    (r"Final accuracy vs.\ learning speed",
     r"window-aware against fixed 8-bit: \rrROneAaccD{} at day~7 but " + M + r"\rrROneAaucMag{} AUC; "
     r"Pareto window-aware against fixed 4-bit: \rrWaExtVsQFourD{} and " + M + r"\rrWaExtVsQFourAucMag{}; "
     r"window-aware on the uplink only gives AUC \rrAucAUpOnly{}, on the downlink only \rrAucADownOnly{}",
     r"If the whole run matters, a fixed dense 4-bit level"),
    (r"Ladder fidelity vs.\ bytes",
     r"a dense-only ladder reaches \rrAccADenseTwoFour{}\,\%, fixed 4-bit \rrAccAQFourTwoFour{}\,\%, "
     r"fixed 2-bit \rrAccAQTwoTwoFour{}\,\%; Pareto against preregistered ladder, AUC $+$\rrHFiveAucMag{} "
     r"(prereg.\ design), $+$\rrASixHFiveMag{} (client EF), $+$\rrASevHFiveMag{} (fresh seeds)",
     r"Keep dense 4-bit in the ladder; avoid 2-bit and sparsified global deltas"),
    (r"Window information vs.\ simplicity",
     r"scarce-contact regimes passing on fresh seeds: none of four; at 1.2\,kbps and uplink 1/8 window-aware "
     r"trails fixed 4-bit by \rrASevRegLowPreMag{} and \rrASevRegEighthPreMag{} points; from 3.6\,kbps "
     r"every compressing policy reaches \rrAccBHighLo{}--\rrAccBHighHi{}\,\%",
     r"A fixed level; under scarce contact a fixed top-$k$ level did best"),
    (r"Model size vs.\ window fit",
     r"linear head \rrAccHLinNone{}\,\% while it fits, \rrAccBLinNoneOneTwo{}\,\% at 1.2\,kbps where it no "
     r"longer does; compressed MLP \rrAccHMlpWaExt{}\,\% at " + M + r"\rrMlpVsLinAucMag{} AUC; RESISC45 linear "
     r"\rrAccResLinNone{}\,\% uncompressed, \rrAccResLinQFour{}\,\% at 4 bits",
     r"Choose head and level so that the compressed update fits most windows"),
    (r"Where error feedback sits",
     r"top-20\,\% at \rrAccEfBothTkTwenty{} / \rrAccEfClientTkTwenty{} / \rrAccEfNoneTkTwenty{}\,\% with EF on "
     r"both sides / client only / none; the server residual raised window-aware by \rrEfInflateMag{} "
     r"\rrEfInflateCI{}",
     r"No server residual when the server tracks replicas; top-$k$ without EF was the most robust"),
    (r"Buffer size and staleness",
     r"$K{=}2$: window-aware \rrAccKTwoWa{}\,\% at day~7; $K{=}8$: its AUC \rrAucKEightWa{} against "
     r"\rrAucWa{} at $K{=}4$; no staleness weight: fixed 8-bit \rrAccKNoSwQEight{}\,\%",
     r"$K{=}8$ here; keep $1/\sqrt{1+\tau}$; every verdict is conditional on $K{=}4$"),
    (r"Safety margin",
     r"window-aware \rrAccCThreeWaLo{}--\rrAccCThreeWaHi{}\,\% for $\sigma \le 60$\,s; a 20\,\% margin costs "
     r"\rrMarginTwentyMag{} points at day~7 and \rrMarginTwentyAucMag{} of AUC",
     r"No margin at the error levels tested"),
]


def build_tables(defined: set[str]) -> None:
    rows = "\n".join(f"{a} & {b} & {c} & {d} \\\\" for a, b, c, d in VERDICT_ROWS)
    tex = rf"""% SINH TỰ ĐỘNG bởi scripts/build_update_section.py -- KHÔNG sửa tay.
\begin{{table}}[t]
\centering
\caption{{What the rerun keeps, changes and refutes. Left: claims of Sections~\ref{{sec:h1}}--\ref{{sec:e6}} and
their numbers as computed in the original round. Right: the rerun with \rrNSeeds{{}} seeds per cell on the pinned
harness, under the preregistered design unless marked ``client EF'' (corrected error-feedback design, seeds
0--15) or ``fresh seeds'' (seeds 16--31, client EF). Differences in accuracy or AUC points, 95\,\% bootstrap CI in
brackets.}}
\label{{tab:rerun}}
\scriptsize
\setlength{{\tabcolsep}}{{3pt}}
\renewcommand{{\arraystretch}}{{1.15}}
\begin{{tabular}}{{@{{}}>{{\raggedright\arraybackslash}}p{{3.35cm}}>{{\raggedright\arraybackslash}}p{{1.75cm}}>{{\raggedright\arraybackslash}}p{{4.7cm}}>{{\raggedright\arraybackslash}}p{{1.75cm}}@{{}}}}
\toprule
Claim in this paper & Original & Rerun & Status \\
\midrule
{rows}
\bottomrule
\end{{tabular}}
\end{{table}}
"""
    _check_used(tex, defined, "tab_update_verdicts")
    (OUT_TAB / "tab_update_verdicts.tex").write_text(tex, encoding="utf-8")

    rows = "\n".join(f"{a} & {b} & {c} \\\\" for a, b, c in TRADEOFF_ROWS)
    tex = rf"""% SINH TỰ ĐỘNG bởi scripts/build_update_section.py -- KHÔNG sửa tay.
\begin{{table}}[t]
\centering
\caption{{Trade-offs of the method, from the rerun (\rrNSeeds{{}} seeds, EuroSAT, 2.4\,kbps unless noted).
Accuracy at day~7 in \%, AUC in points. Rows other than the fresh-seed tests are exploratory.}}
\label{{tab:tradeoffs}}
\scriptsize
\setlength{{\tabcolsep}}{{3pt}}
\renewcommand{{\arraystretch}}{{1.15}}
\begin{{tabular}}{{@{{}}>{{\raggedright\arraybackslash}}p{{2.0cm}}>{{\raggedright\arraybackslash}}p{{6.6cm}}>{{\raggedright\arraybackslash}}p{{3.1cm}}@{{}}}}
\toprule
Trade-off & Evidence & Practical choice \\
\midrule
{rows}
\bottomrule
\end{{tabular}}
\end{{table}}
"""
    _check_used(tex, defined, "tab_update_tradeoffs")
    (OUT_TAB / "tab_update_tradeoffs.tex").write_text(tex, encoding="utf-8")


# ---------------------------------------------------------------- hình
REGIME = {"gssvalbard": "1 ground station", "gssvalbard+punta_arenas": "2 ground stations",
          "r1200": "1.2 kbps", "u0p125": "uplink 1/8"}


def _metric(entry: dict, metric: str) -> dict:
    return entry["test"] if entry["metric"] == metric else entry["other_metrics"][metric]


def build_figure() -> None:
    a7 = json.loads(CONF.read_text(encoding="utf-8"))["A7"]
    rows = []  # (nhãn, màu, marker, entry)
    a1 = a7["A7_1"]
    rows.append(("R1b-r: vs permuted, EuroSAT", C_PRE, "o", a1["R1b-r"]))
    rows.append(("R2-r: vs permuted, RESISC45", C_PRE, "o", a1["R2-r"]))
    rows.append(("H5-r: Pareto vs prereg. ladder", C_PAR, "D", a1["H5-r"]))
    n_a1 = len(rows)
    for key, lab in REGIME.items():
        for lad, col, mk, name in (("wa", C_PRE, "o", "prereg."), ("wa_ext", C_PAR, "D", "Pareto")):
            rows.append((f"{lab}, {name} ladder", col, mk, a7["A7_2"][f"{key}:{lad}"]))

    # vị trí y: nhóm A7-1 ở trên, khoảng trống, rồi A7-2
    ys = [len(rows) - i + 1 for i in range(n_a1)] + [len(rows) - i for i in range(n_a1, len(rows))]
    # Nhãn dòng nằm TRONG khổ LNCS (left margin), để hình chèn 1:1 mà chữ không bị thu nhỏ.
    fig, axes = plt.subplots(1, 2, figsize=(LNCS_TEXTWIDTH_IN, 3.4), sharey=True)
    fig.subplots_adjust(left=0.415, right=0.985, top=0.95, bottom=0.25, wspace=0.16)
    for ax, metric, title in ((axes[0], "acc_final", r"$\Delta$ accuracy at day 7 (points)"),
                              (axes[1], "acc_auc_norm", r"$\Delta$ AUC (points)")):
        ax.axvline(0, color=INK2, lw=0.8, zorder=1)
        for (lab, col, mk, e), y in zip(rows, ys):
            t = _metric(e, metric)
            d, lo, hi = t["mean_diff"] * 100, t["ci95_lo"] * 100, t["ci95_hi"] * 100
            primary = e["metric"] == metric
            confirmed = primary and e["verdict"] == "CONFIRMED"
            ax.plot([lo, hi], [y, y], color=col, lw=1.4, solid_capstyle="round", zorder=2)
            ax.plot(d, y, marker=mk, ms=4.6, color=col, mfc=col if confirmed else "white", mew=1.2, zorder=3)
            if primary and t.get("p_holm", 1.0) < 0.05 and not confirmed:
                # có ý nghĩa nhưng NGƯỢC chiều dự đoán: đánh dấu bằng vòng ngoài
                ax.plot(d, y, marker="o", ms=8.5, mfc="none", mec=INK, mew=0.7, zorder=4)
        ax.set_xlabel(title, fontsize=8)
        ax.tick_params(axis="x", labelsize=7)
        ax.grid(axis="y", visible=False)
        ax.axhline(ys[n_a1 - 1] - 1, color=GRID, lw=0.8)
    axes[0].set_yticks(ys, [r[0] for r in rows], fontsize=7)
    axes[0].tick_params(axis="y", length=0)
    axes[1].tick_params(axis="y", length=0)
    top = ys[0] + 0.9
    axes[0].set_ylim(min(ys) - 0.7, top)
    axes[0].text(-0.02, ys[0] + 0.75, "Replication (A7-1)", transform=axes[0].get_yaxis_transform(),
                 ha="right", va="center", fontsize=7, fontweight="bold", color=INK)
    axes[0].text(-0.02, ys[n_a1] + 0.75, "Window-aware vs fixed 4-bit (A7-2)",
                 transform=axes[0].get_yaxis_transform(), ha="right", va="center", fontsize=7,
                 fontweight="bold", color=INK)
    handles = [
        Line2D([], [], color=C_PRE, marker="o", mfc="white", lw=1.4, ms=4.6, label="preregistered ladder"),
        Line2D([], [], color=C_PAR, marker="D", mfc="white", lw=1.4, ms=4.6, label="Pareto ladder"),
        Line2D([], [], color=INK2, marker="o", mfc=INK2, lw=0, ms=4.6, label="filled: confirmed (Holm)"),
        Line2D([], [], color=INK, marker="o", mfc="none", lw=0, ms=8.5, mew=0.7,
               label="ring: significant, opposite sign"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=7, bbox_to_anchor=(0.5, 0.0),
               handlelength=1.6, columnspacing=1.6)
    OUT_FIG.mkdir(parents=True, exist_ok=True)
    # không cắt bbox: giữ đúng bề rộng khối chữ LNCS
    fig.savefig(OUT_FIG / "fig_update_a7.pdf", bbox_inches=None)
    fig.savefig(OUT_FIG / "fig_update_a7.png", dpi=200, bbox_inches=None)
    plt.close(fig)


def main() -> int:
    OUT_TAB.mkdir(parents=True, exist_ok=True)
    macros = build_macros()
    build_tables(set(macros))
    build_figure()
    print(f"macros_update.tex: {len(macros)} macro (tiền tố {PREFIX})")
    print("tab_update_verdicts.tex, tab_update_tradeoffs.tex, fig_update_a7.pdf/.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
