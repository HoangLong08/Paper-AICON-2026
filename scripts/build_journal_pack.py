"""Đóng gói bản thảo journal thành một zip upload thẳng lên Overleaf: journal-overleaf.zip.

    python scripts/build_journal_pack.py

Chạy trước (theo thứ tự):
    run_stats_journal.py -> build_tables_journal.py -> paper_macros_journal.py -> build_figures_journal.py
    cd journal && latexmk -pdf main.tex && latexmk -pdf results_book.tex

Cấu trúc zip (không có thư mục bọc, main.tex nằm ở gốc để Overleaf nhận làm file chính):
    main.tex, refs.bib                 bản thảo IEEEtran
    results_book.tex                   supplementary: đủ mọi bảng và hình
    figures/, tables/                  hình và bảng sinh tự động (gồm tables/macros.tex, tables/paper_macros.tex)
    notes/main.pdf, notes/results_book.pdf   bản đã biên dịch để đọc nhanh
    notes/REPORT.md, notes/REVIEW_ARS.md, notes/data/   báo cáo nội bộ, review, dữ liệu tóm tắt
    README.md                          commit, các chỗ còn \\pend / \\authorsconfirm
mtime cố định để cùng nội dung thì zip trùng byte.

    python scripts/build_journal_pack.py --results-only

Gói cập nhật gửi thầy: p5-results-pack.zip, KHÔNG có bản thảo journal (main.tex, refs.bib, main.pdf).
    REPORT.md, results_book.pdf        báo cáo cập nhật 16 seed + ablation + trade-off, đủ mọi hình và bảng
    results_book.tex, figures/, tables/   nguồn để biên dịch lại results book
    notes/REVIEW_ARS.md, notes/data/   review phương pháp, dữ liệu tóm tắt
    README.md                          commit, nội dung gói
Chế độ này không xoá journal-overleaf.zip hay journal-results-pack.zip.

    python scripts/build_journal_pack.py --figures-only

Gói gửi thầy từ 08/12: p5-figures.zip, CHỈ hình kết quả, mỗi hình một file riêng.
    01_....png ... 11_....png          PNG 300 dpi, đánh số theo thứ tự đọc
    pdf/01_....pdf ...                 cùng hình, bản vector
    00_danh_sach_hinh.txt              mỗi hình cho thấy gì, commit
Bỏ fig01_harness (sơ đồ hệ thống) và fig02_geometry (hình học pass): không phải kết quả.
Hình 05 (Amendment 7) lấy từ paper/figures (scripts/build_update_section.py).
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / "results" / "j"
OUT = ROOT / "journal"
ZIP = ROOT / "journal-overleaf.zip"
OLD_ZIP = ROOT / "journal-results-pack.zip"
RESULTS_ZIP = ROOT / "p5-results-pack.zip"
FIGURES_ZIP = ROOT / "p5-figures.zip"
FIXED_TIME = (2026, 12, 1, 0, 0, 0)

# (thư mục nguồn, stem nguồn, tên trong zip, hình cho thấy gì). Không có số kết quả gõ tay ở đây:
# số nằm trên chính hình, sinh từ results/j/.
_JF, _PF = OUT / "figures", ROOT / "paper" / "figures"
RESULT_FIGURES = [
    (_JF, "fig03_time_by_rate", "01_time_by_rate",
     "Accuracy của mô hình toàn cục theo thời gian mô phỏng (7 ngày) ở 4 tốc độ downlink. QI-KAN 19,5k, "
     "FedBuff K=4, Dirichlet alpha=0,5, thiết kế error feedback (EF) gốc. Đường: trung bình 16 seed; dải: CI 95 %."),
    (_JF, "fig04_forest_R1", "02_R1_forest",
     "Kiểm định R1 ở 2,4 kbps, seed 0-15: hiệu window-aware (WA) trừ từng arm, theo acc@7d, AUC chuẩn hoá và "
     "accuracy 24 h cuối. Các arm top-k chạy với lỗi EF phía server, nên khoảng cách lớn của chúng không phải "
     "bằng chứng cho WA."),
    (_JF, "fig11_seed_spread", "03_seed_spread",
     "Accuracy ngày 7 của từng seed (chấm) và trung bình (vạch) cho 5 chính sách ở 2,4 kbps, thiết kế EF gốc."),
    (_JF, "fig12_ef_correction", "04_ef_correction",
     "Cùng cấu hình dưới 3 chế độ EF ở 2,4 kbps, 16 seed: rỗng = EF cả hai phía (thiết kế gốc, có lỗi); "
     "đặc = chỉ client (thiết kế đúng); dấu x = không EF. (a) EuroSAT acc@7d, (b) EuroSAT AUC, (c) RESISC45 acc@7d."),
    (_PF, "fig_update_a7", "05_A7_fresh_seeds",
     "Kiểm định trên seed mới 16-31 với thiết kế EF đúng (Amendment 7). Trên: nhóm lặp lại R1b, R2, H5. "
     "Dưới: WA so với fixed 4-bit ở 4 vùng ít liên lạc, mỗi vùng hai thang nén. Chấm đặc: xác nhận (Holm); "
     "vòng đen: có ý nghĩa nhưng ngược chiều dự đoán."),
    (_JF, "fig05_mechanism", "06_mechanism",
     "Ablation cơ chế ở 2,4 kbps, thiết kế EF gốc: (a) thành phần thang nén, (b) tỉ lệ lượt truyền ở từng mức "
     "nén theo chiều, (c) tắt EF cho top-20 % và cho WA."),
    (_JF, "fig06_regime_map", "07_regime_map",
     "Bản đồ chế độ liên kết, thiết kế EF gốc: (a) acc@7d theo tốc độ downlink 1,2-9,6 kbps, "
     "(b) acc@7d theo tỉ số uplink/downlink 1/8-1 ở 2,4 kbps, có head linear nhỏ."),
    (_JF, "fig07_model_fits_window", "08_model_fits_window",
     "acc@7d theo kích thước một bản cập nhật fp32, theo họ head và cỡ: không nén (dấu x), có WA (tròn: thang "
     "prereg; thoi: thang Pareto). Vùng tô: bản cập nhật vừa cửa sổ uplink trung vị ở 2,4 kbps. "
     "(a) EuroSAT, (b) RESISC45."),
    (_JF, "fig08_robustness", "09_robustness",
     "Độ vững, thiết kế EF gốc: (a) sai số dự báo độ dài cửa sổ theo safety margin, (b) mức lệch nhãn, "
     "(c) chòm vệ tinh và số trạm mặt đất, (d) kích thước buffer FedBuff và trọng số staleness."),
    (_JF, "fig09_horizon_14d", "10_horizon_14d",
     "Chân trời 14 ngày (lịch pass sinh lại cho 14 ngày từ cùng TLE), 16 seed; vạch dọc là ngày 7."),
    (_JF, "fig10_centralised_heads", "11_centralised_heads",
     "Huấn luyện tập trung 4 họ head ở cùng ngân sách tham số: (a) EuroSAT, (b) RESISC45, "
     "(c) quét learning rate ở ngân sách 19,5k."),
]


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def _marks(tex: str, cmd: str) -> list[str]:
    """Nội dung các \\cmd{...} (cân ngoặc), bỏ dòng comment, theo thứ tự xuất hiện."""
    tex = re.sub(r"(?m)(?<!\\)%.*$", "", tex)
    out, i, key = [], 0, "\\" + cmd + "{"
    while (i := tex.find(key, i)) >= 0:
        j, depth = i + len(key), 1
        while depth and j < len(tex):
            depth += {"{": 1, "}": -1}.get(tex[j], 0)
            j += 1
        body = " ".join(tex[i + len(key): j - 1].split())
        if not body.startswith("#"):  # bỏ định nghĩa \newcommand
            out.append(body)
        i = j
    return out


def readme(main_tex: str) -> str:
    commit = _git("rev-parse", "--short=12", "HEAD")
    dirty = bool(_git("status", "--porcelain", "--", "journal", "scripts"))
    pend = _marks(main_tex, "pend")
    auth = _marks(main_tex, "authorsconfirm")
    macros = (OUT / "tables" / "paper_macros.tex").read_text(encoding="utf-8")
    n_pend_macro = len(re.findall(r"\\newcommand\{\\\w+\}\{\\pend", macros))
    lines = [
        "# Bản thảo journal, paper #5",
        "",
        f"Sinh từ commit `{commit}`{' (có thay đổi chưa commit trong journal/ hoặc scripts/)' if dirty else ''}"
        " bằng `scripts/build_journal_pack.py`.",
        "",
        "**Overleaf:** New Project → Upload Project → chọn zip này. File chính là `main.tex` (IEEEtran journal),"
        " compiler pdfLaTeX. `results_book.tex` là phụ lục: đủ mọi bảng và hình. Bản đã biên dịch nằm ở `notes/`.",
        "",
        "**Quy ước:**",
        "- Mọi con số trong văn xuôi là macro trong `tables/paper_macros.tex` và `tables/macros.tex`."
        " Hai file này do script sinh từ `results/j/`. Không gõ số bằng tay.",
        "- `\\pend{...}` (chữ đỏ) là chỗ chờ kết quả wave 5 (Amendment 6) và wave 6 (Amendment 7).",
        "- `\\authorsconfirm{...}` (chữ xanh) là ô để tác giả điền.",
        "",
        f"## Còn chờ kết quả: {len(pend)} chỗ `\\pend` trong văn bản, {n_pend_macro} macro số liệu đang pending",
        "",
        *[f"- {p}" for p in pend],
        "",
        f"## Tác giả cần điền ({len(auth)})",
        "",
        *[f"- {a}" for a in auth],
        "",
    ]
    return "\n".join(lines)


def results_readme() -> str:
    commit = _git("rev-parse", "--short=12", "HEAD")
    dirty = bool(_git("status", "--porcelain", "--", "journal", "scripts"))
    return "\n".join([
        "# Paper #5: gói cập nhật 16 seed + ablation",
        "",
        f"Sinh từ commit `{commit}`{' (có thay đổi chưa commit trong journal/ hoặc scripts/)' if dirty else ''}"
        " bằng `python scripts/build_journal_pack.py --results-only`.",
        "",
        "Bài hội nghị giữ nguyên nội dung; nguồn LaTeX của bài nằm trong `paper-overleaf.zip`, không nằm ở đây.",
        "",
        "**Đọc trước:**",
        "- `REPORT.md`: báo cáo cập nhật (tiếng Việt). Mục 0 đối chiếu từng kết luận của bài hội nghị;"
        " mục 1 là trade-off của phương pháp; mục 7 là hàm ý đối với bài hội nghị.",
        "- `results_book.pdf`: đủ mọi hình và bảng, caption tiếng Anh.",
        "",
        "**Nguồn:** `results_book.tex` + `figures/` + `tables/` biên dịch lại được bằng pdfLaTeX (IEEEtran)."
        " Mọi bảng và macro số liệu do script sinh từ `results/j/`. `notes/data/` là dữ liệu tóm tắt"
        " (thống kê theo cell, kiểm định khẳng định, kiểm tất định).",
        "",
    ])


def collect_data() -> Path:
    data = OUT / "data"
    data.mkdir(parents=True, exist_ok=True)
    for src in (J / "stats" / "cells.csv", J / "stats" / "confirmatory.json", J / "stats" / "paired_explore.csv",
                J / "stats" / "determinism.json", J / "stats" / "sensitivity_F.json", J / "runs" / "coverage.csv",
                J / "runs" / "determinism.csv"):
        if src.exists():
            shutil.copy2(src, data / (src.name if src.parent.name == "stats" else f"runs_{src.name}"))
    return data


def write_zip(path: Path, entries: list[tuple[str, bytes]]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, blob in entries:
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, blob)


def main_results_only() -> None:
    data = collect_data()
    entries: list[tuple[str, bytes]] = []
    for name in ("REPORT.md", "results_book.pdf", "results_book.tex"):
        entries.append((name, (OUT / name).read_bytes()))
    for sub in ("figures", "tables"):
        entries += [(p.relative_to(OUT).as_posix(), p.read_bytes())
                    for p in sorted((OUT / sub).rglob("*")) if p.is_file()]
    if (OUT / "REVIEW_ARS.md").exists():
        entries.append(("notes/REVIEW_ARS.md", (OUT / "REVIEW_ARS.md").read_bytes()))
    entries += [(f"notes/{p.relative_to(OUT).as_posix()}", p.read_bytes())
                for p in sorted(data.rglob("*")) if p.is_file()]
    entries.append(("README.md", results_readme().encode("utf-8")))
    write_zip(RESULTS_ZIP, entries)
    print(f"[pack] {len(entries)} file -> {RESULTS_ZIP.name} ({RESULTS_ZIP.stat().st_size / 1e6:.1f} MB)")


def main_figures_only() -> None:
    commit = _git("rev-parse", "--short=12", "HEAD")
    dirty = bool(_git("status", "--porcelain", "--", "journal", "paper/figures", "scripts"))
    entries: list[tuple[str, bytes]] = []
    lines = [
        "Paper #5: hình kết quả cuối (chạy lại 16 seed + ablation)",
        "",
        "Mỗi hình một file PNG (300 dpi) ở thư mục gốc; bản vector cùng tên trong thư mục pdf/.",
        "Chữ trên hình và chú thích trục bằng tiếng Anh. Mọi số trên hình do script sinh từ kết quả đã chạy.",
        "16 seed mỗi cấu hình, EuroSAT trừ khi ghi RESISC45; uplink = downlink/4 trừ khi ghi khác.",
        "",
    ]
    for src_dir, stem, name, desc in RESULT_FIGURES:
        for ext, arc in (("png", f"{name}.png"), ("pdf", f"pdf/{name}.pdf")):
            p = src_dir / f"{stem}.{ext}"
            if not p.exists():
                raise SystemExit(f"Thiếu hình: {p}")
            entries.append((arc, p.read_bytes()))
        lines += [f"{name}.png", f"    {desc}", ""]
    lines += [
        f"Sinh từ commit {commit}{' (có thay đổi chưa commit)' if dirty else ''} bằng "
        "python scripts/build_journal_pack.py --figures-only.",
        "",
    ]
    entries.insert(0, ("00_danh_sach_hinh.txt", "\r\n".join(lines).encode("utf-8-sig")))
    write_zip(FIGURES_ZIP, entries)
    print(f"[pack] {len(RESULT_FIGURES)} hình ({len(entries)} file) -> {FIGURES_ZIP.name} "
          f"({FIGURES_ZIP.stat().st_size / 1e6:.1f} MB)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-only", action="store_true",
                    help="gói cập nhật gửi thầy (p5-results-pack.zip), không có bản thảo journal")
    ap.add_argument("--figures-only", action="store_true",
                    help="chỉ hình kết quả, mỗi hình một file (p5-figures.zip)")
    args = ap.parse_args()
    if args.figures_only:
        main_figures_only()
        return
    if args.results_only:
        main_results_only()
        return

    data = collect_data()
    entries: list[tuple[str, bytes]] = []
    for name in ("main.tex", "refs.bib", "results_book.tex"):
        entries.append((name, (OUT / name).read_bytes()))
    for sub in ("figures", "tables"):
        entries += [(p.relative_to(OUT).as_posix(), p.read_bytes())
                    for p in sorted((OUT / sub).rglob("*")) if p.is_file()]
    for name in ("main.pdf", "results_book.pdf", "REPORT.md", "REVIEW_ARS.md"):
        if (OUT / name).exists():
            entries.append((f"notes/{name}", (OUT / name).read_bytes()))
    entries += [(f"notes/{p.relative_to(OUT).as_posix()}", p.read_bytes())
                for p in sorted(data.rglob("*")) if p.is_file()]
    entries.append(("README.md", readme((OUT / "main.tex").read_text(encoding="utf-8")).encode("utf-8")))

    write_zip(ZIP, entries)
    if OLD_ZIP.exists():
        OLD_ZIP.unlink()
        print(f"[pack] đã xoá {OLD_ZIP.name} (thay bằng {ZIP.name})")
    print(f"[pack] {len(entries)} file -> {ZIP.name} ({ZIP.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
