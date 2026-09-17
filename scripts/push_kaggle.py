"""Đẩy một script đã sinh (notebooks/kaggle_<name>.py) lên Kaggle bằng CLI.

    python scripts/push_kaggle.py --name features --gpu --dataset apollo2506/eurosat-dataset
    python scripts/push_kaggle.py --name e1_models --kernel hlongg28/p5-features

Vì sao CLI thay vì MCP `save_notebook`: cùng tài khoản, cùng token tĩnh, nhưng
CLI đọc file trực tiếp (63 KB × 8 notebook không phải đi qua ngữ cảnh mô hình).
Theo dõi / tải kết quả vẫn qua MCP (`get_notebook_session_status`,
`download_notebook_output`). Metadata sinh ở thư mục tạm; slug = p5-<name>.

In ra dòng provenance để dán vào docs/RESULTS.md.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER = "hlongg28"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="hậu tố của notebooks/kaggle_<name>.py")
    ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--internet", action="store_true", default=True)
    ap.add_argument("--dataset", action="append", default=[])
    ap.add_argument("--kernel", action="append", default=[], help="output notebook trước làm input (user/slug)")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    src = ROOT / "notebooks" / f"kaggle_{args.name}.py"
    text = src.read_text(encoding="utf-8")
    commit = re.search(r"^SOURCE_COMMIT = \"(\w+)\"", text, re.M).group(1)
    dirty = re.search(r"^SOURCE_DIRTY = (\w+)", text, re.M).group(1)
    slug = f"p5-{args.name.replace('_', '-')}"
    meta = {
        "id": f"{USER}/{slug}",
        "title": slug,
        "code_file": src.name,
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": bool(args.gpu),
        "enable_tpu": False,
        "enable_internet": bool(args.internet),
        "dataset_sources": args.dataset,
        "competition_sources": [],
        "kernel_sources": args.kernel,
        "model_sources": [],
    }
    tmp = Path(tempfile.mkdtemp(prefix="p5push_"))
    shutil.copy(src, tmp / src.name)
    (tmp / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    if args.dry:
        return
    r = subprocess.run([sys.executable, "-m", "kaggle", "kernels", "push", "-p", str(tmp)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout.strip()); print(r.stderr.strip()[-800:])
    # CLI trả mã 0 cả khi push bị từ chối (vd. "Maximum batch CPU session count") -> đọc stdout
    if r.returncode != 0 or "successfully pushed" not in r.stdout:
        raise SystemExit(f"[push] THẤT BẠI: {args.name}")
    print(f"[prov] {slug} <- notebooks/kaggle_{args.name}.py @commit {commit[:12]} dirty={dirty} "
          f"gpu={args.gpu} datasets={args.dataset} kernels={args.kernel}")


if __name__ == "__main__":
    main()
