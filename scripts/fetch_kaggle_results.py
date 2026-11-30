"""Tải output một notebook Kaggle về đúng results/<exp>/ (gộp shard, không xoá dòng cũ).

    python scripts/fetch_kaggle_results.py p5-e3-s0 p5-e3-s2 ...
    python scripts/fetch_kaggle_results.py --raw p5-j-w1s0 ...      # journal -> results/j/_raw/<slug>/

Chỉ copy results/**; bỏ torchhub và log. In ra dòng provenance (commit, sha đầu vào).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER = "hlongg28"


def fetch_raw(slug: str) -> Path:
    """Journal: tải NGUYÊN output vào results/j/_raw/<slug>/ (không gộp, không ghi đè
    file khác slug). Gộp + kiểm canary do scripts/merge_journal.py làm."""
    dst = ROOT / "results" / "j" / "_raw" / slug
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    r = subprocess.run([sys.executable, "-m", "kaggle", "kernels", "output", f"{USER}/{slug}", "-p", str(dst)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    n = sum(1 for f in dst.rglob("*") if f.is_file())
    if not (dst / "results").is_dir():
        print(r.stdout[-300:], r.stderr[-500:])
        raise SystemExit(f"{slug}: không có thư mục results/ trong output")
    print(f"[raw ] {slug}: {n} file -> {dst.relative_to(ROOT)}")
    return dst


def fetch(slug: str) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="p5dl_"))
    r = subprocess.run([sys.executable, "-m", "kaggle", "kernels", "output", f"{USER}/{slug}", "-p", str(tmp)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    # CLI trả mã 1 cả khi mọi file đã tải (nó vấp file log rỗng) -> xét theo thư mục có thật
    src = tmp / "results"
    if not src.is_dir():
        print(r.stdout[-300:], r.stderr[-500:])
        raise SystemExit(f"{slug}: không có thư mục results/ trong output")
    for exp_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        dst = ROOT / "results" / exp_dir.name
        dst.mkdir(parents=True, exist_ok=True)
        n = 0
        for f in exp_dir.rglob("*"):
            if f.is_file():
                out = dst / f.relative_to(exp_dir)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, out)
                n += 1
        man = dst / "run-manifest.json"
        prov = ""
        if man.exists():
            m = json.loads(man.read_text(encoding="utf-8"))
            prov = (f"commit {m.get('git_commit', '?')[:12]} dirty={m.get('git_dirty')} "
                    f"feat={(m.get('features_sha256') or '')[:12]} passes={(m.get('passes_sha256') or '')[:12]} "
                    f"shard={m.get('shard')} runs={m.get('n_runs')} synthetic={m.get('synthetic')}")
        print(f"[dl  ] {slug}: {exp_dir.name} {n} file -> results/{exp_dir.name}  {prov}")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    raw = "--raw" in args
    for s in (a for a in args if a != "--raw"):
        fetch_raw(s) if raw else fetch(s)
