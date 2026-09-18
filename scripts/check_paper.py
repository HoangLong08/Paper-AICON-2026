"""Cổng kiểm tra trước khi nộp: chuỗi cấm + PLACEHOLDER + provenance.

    python scripts/check_paper.py [paper/main.tex ...]

Mặc định quét paper/**/*.tex (bản nộp). `de-xuat/de-xuat.tex` KHÔNG nằm trong
tập mặc định: đó là tài liệu lưu trữ, cố ý giữ nguyên `\\key{PLACEHOLDER}` và
`\\key{CẦN VERIFY}` của bản đề xuất gốc để đối chiếu; quét nó thì cổng không bao
giờ PASS được. Vẫn kiểm được khi truyền tường minh:

    python scripts/check_paper.py de-xuat/de-xuat.tex

Comment LaTeX (%...) bị bỏ trước khi quét. Thoát mã 1 nếu có vi phạm.

Chuỗi cấm (paper #3/#4 + preregistration §1 H2): mọi phát biểu ưu thế lượng tử,
"first", "outperforms SOTA", em-dash. `--` (en-dash) được phép.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN = [
    (r"quantum\s+advantage", "ưu thế lượng tử"),
    (r"quantum\s+speed-?up", "ưu thế lượng tử"),
    (r"quantum\s+supremacy", "ưu thế lượng tử"),
    (r"exponential(ly)?\s+(faster|speed)", "ưu thế lượng tử ngầm"),
    (r"\bthe\s+first\b|\bfirst\s+(work|study|approach|to)\b|\bnovel\s+first\b", "claim 'first' chưa collision-check"),
    (r"outperforms?\s+(the\s+)?(state[- ]of[- ]the[- ]art|SOTA)", "overclaim SOTA"),
    (r"state-of-the-art\s+(performance|accuracy|results)", "overclaim SOTA"),
    (r"—|-{3,}", "em-dash (dùng dấu phẩy / hai chấm / ngoặc)"),
    (r"\\key\{PLACEHOLDER\}|\[PLACEHOLDER\]|\[TODO\]|\[UNVERIFIED\]|CẦN VERIFY", "placeholder còn sót"),
]


def strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in text.splitlines())


def main() -> int:
    # Console Windows mặc định cp1252 -> print dòng tiếng Việt sẽ ném UnicodeEncodeError
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    files = [Path(a).resolve() for a in sys.argv[1:]] or sorted((ROOT / "paper").rglob("*.tex"))
    n_bad = 0
    for f in files:
        if not f.exists():
            continue
        text = strip_comments(f.read_text(encoding="utf-8"))
        for i, ln in enumerate(text.splitlines(), 1):
            for pat, why in FORBIDDEN:
                if re.search(pat, ln, flags=re.IGNORECASE):
                    n_bad += 1
                    rel = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
                    print(f"{rel}:{i}: [{why}] {ln.strip()[:100]}")
    print(f"{'PASS' if n_bad == 0 else 'FAIL'}: {n_bad} vi phạm trong {len(files)} file")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
