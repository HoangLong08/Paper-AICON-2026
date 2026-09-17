"""Snapshot TLE từ CelesTrak vào data/tle/ kèm ngày tải + sha256.

    python scripts/fetch_tle.py --group planet

Vì sao snapshot thay vì tải lúc chạy: TLE thay đổi hằng ngày; nếu Kaggle tải
lúc chạy thì lịch pass (và mọi số phía sau) không tái lập được. File snapshot
được commit, sha256 ghi vào manifest của mọi run dùng nó.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "tle"
URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default="planet")
    args = ap.parse_args()

    url = URL.format(group=args.group)
    req = urllib.request.Request(url, headers={"User-Agent": "paper5-fetch-tle/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode("utf-8")
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    if len(lines) % 3 != 0 or not lines[1].startswith("1 "):
        raise SystemExit(f"TLE không đúng định dạng 3 dòng: {len(lines)} dòng")
    n_sat = len(lines) // 3

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{args.group}_{stamp}.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    sha = hashlib.sha256(path.read_bytes()).hexdigest()

    meta = {
        "group": args.group,
        "url": url,
        "fetched_utc": now.isoformat(),
        "n_sat": n_sat,
        "file": path.name,
        "sha256": sha,
    }
    (OUT / f"{args.group}_{stamp}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
