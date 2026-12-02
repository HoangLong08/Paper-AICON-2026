"""Đóng gói kết quả journal gửi thầy: journal/ (hình, bảng, results book, REPORT) + dữ liệu tóm tắt -> zip.

    python scripts/build_journal_pack.py

Yêu cầu đã chạy trước: run_stats_journal.py, build_tables_journal.py, build_figures_journal.py,
và `cd journal && latexmk -pdf results_book.tex`.
Sinh: journal/data/{cells.csv, confirmatory.json, paired_explore.csv, determinism.json, coverage.csv}
      journal-results-pack.zip (gốc repo, gitignore) — mtime cố định để zip tái lập byte.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / "results" / "j"
OUT = ROOT / "journal"
ZIP = ROOT / "journal-results-pack.zip"
FIXED_TIME = (2026, 12, 1, 0, 0, 0)


def main() -> None:
    data = OUT / "data"
    data.mkdir(parents=True, exist_ok=True)
    for src in (J / "stats" / "cells.csv", J / "stats" / "confirmatory.json", J / "stats" / "paired_explore.csv",
                J / "stats" / "determinism.json", J / "stats" / "sensitivity_F.json", J / "runs" / "coverage.csv",
                J / "runs" / "determinism.csv"):
        if src.exists():
            shutil.copy2(src, data / (src.name if src.parent.name == "stats" else f"runs_{src.name}"))
    files = []
    for sub in ("figures", "tables", "data"):
        files += sorted(p for p in (OUT / sub).rglob("*") if p.is_file())
    for extra in ("REPORT.md", "REVIEW_ARS.md", "OUTLINE.md", "results_book.pdf", "results_book.tex"):
        if (OUT / extra).exists():
            files.append(OUT / extra)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            info = zipfile.ZipInfo(f"journal-results/{f.relative_to(OUT).as_posix()}", FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
    print(f"[pack] {len(files)} file -> {ZIP.name} ({ZIP.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
