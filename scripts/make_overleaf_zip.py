"""Đóng gói paper/ thành 1 zip nạp thẳng lên Overleaf (Upload Project).

    python scripts/make_overleaf_zip.py [-o duong/dan/ten.zip]

Chỉ lấy nguồn cần để biên dịch: main.tex, refs.bib, tables/*.tex, figures/*.pdf
(main.tex chỉ \\includegraphics bản .pdf — bản .png bỏ ra cho nhẹ), llncs.cls +
splncs04.bst (Springer LNCS, ghim phiên bản thay vì dựa vào TeX Live của Overleaf),
cộng main.bbl làm phao nếu Overleaf không chạy BibTeX. File phụ
(.aux/.log/.fls/...) bị loại.

Zip mang kèm README-overleaf.md ghi commit + nhánh lúc đóng gói, để người nhận
truy ngược được con số về đúng lần chạy — cùng cơ chế traceability của
scripts/build_kaggle_script.py.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

# Console Windows mặc định cp1252 -> in tiếng Việt là UnicodeEncodeError.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"

# (glob tương đối so với paper/, bắt buộc phải có ít nhất 1 file?)
PATTERNS: list[tuple[str, bool]] = [
    ("main.tex", True),
    ("llncs.cls", True),
    ("splncs04.bst", True),
    ("refs.bib", True),
    ("main.bbl", False),
    ("tables/*.tex", True),
    ("figures/*.pdf", True),
]

README = """# Paper #5 — nguồn LaTeX cho Overleaf

Biên dịch: **pdfLaTeX** + BibTeX (mặc định của Overleaf). File chính: `main.tex`.
Định dạng Springer LNCS: `llncs.cls` (v2.26) và `splncs04.bst` nằm sẵn trong zip,
không cần cài thêm gì.

Nếu Overleaf không tự chọn file chính: Menu → Settings → Main document → `main.tex`.

Bài đang **hiện tên 3 tác giả** (`\\anonymousfalse` trong `main.tex`). Nếu venue
bình duyệt kín hai chiều (double-blind): đổi thành `\\anonymoustrue` trước khi nộp.

Mọi bảng trong `tables/` và mọi con số trong văn xuôi (qua `tables/macros.tex`)
đều sinh tự động từ `results/` bằng `scripts/build_tables.py`; hình trong
`figures/` sinh bằng `scripts/build_figures.py`. **Đừng sửa số trực tiếp trong
các file đó** — sửa ở repo rồi đóng gói lại.

Mục 7 (`sec:rerun`, chạy lại 16 seed + ablation + trade-off) thêm vào sau, phần
cũ giữ nguyên. Số của nó qua `tables/macros_update.tex` (tiền tố `rr`), hai bảng
`tables/tab_update_*.tex` và hình `figures/fig_update_a7.pdf`, đều sinh bằng
`scripts/build_update_section.py` từ kết quả chiến dịch đã commit (`results/j/`).

Đóng gói lúc: {stamp}
Commit: {commit} (nhánh {branch}){dirty}
"""


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "?"


def collect() -> list[Path]:
    files: list[Path] = []
    for pattern, required in PATTERNS:
        hits = sorted(PAPER.glob(pattern))
        if required and not hits:
            raise SystemExit(f"Thiếu file bắt buộc: paper/{pattern}")
        files.extend(hits)
    return files


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "paper-overleaf.zip")
    args = ap.parse_args()

    files = collect()
    dirty = git("status", "--porcelain")
    readme = README.format(
        stamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        commit=git("rev-parse", "--short=12", "HEAD"),
        branch=git("rev-parse", "--abbrev-ref", "HEAD"),
        dirty=" — CẢNH BÁO: working tree còn thay đổi chưa commit" if dirty else "",
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(PAPER).as_posix())
        z.writestr("README-overleaf.md", readme)

    total = sum(f.stat().st_size for f in files)
    print(f"{args.out}  ({args.out.stat().st_size / 1024:.0f} KB nén / {total / 1024:.0f} KB gốc)")
    for f in files:
        print(f"  {f.relative_to(PAPER).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
