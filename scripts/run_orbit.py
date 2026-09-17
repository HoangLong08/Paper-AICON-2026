"""E0 — Harness quỹ đạo: TLE → SGP4 (Skyfield) → lịch visibility.

    python scripts/run_orbit.py --config configs/e0_orbit.yaml

Sinh ra results/e0_orbit/
    passes_planet.csv       lịch pass chòm thật (đầu vào của run_fl.py)
    passes_walker.csv       lịch pass chòm Walker-Star tổng hợp
    walker_star.tle         TLE tổng hợp đã xuất (để tái lập không cần code)
    pass_stats.csv          Bảng 1: phân bố độ dài pass, gap, contact fraction
    capacity_table.csv      dung lượng cửa sổ median theo từng rate
    run-manifest.json

CPU, vài phút. Không có số "kết quả" nào ở đây theo nghĩa hiệu năng — chỉ mô tả hình học.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.manifest import load_config, sha256_file, write_manifest  # noqa: E402
from src.orbit.linkbudget import Link  # noqa: E402
from src.orbit.tle import load_tle, walker_star, write_tle  # noqa: E402
from src.orbit.visibility import GroundStation, compute_passes, pass_stats  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/e0_orbit.yaml")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    cfg = load_config(ROOT / args.config if not Path(args.config).is_absolute() else args.config)
    out = Path(args.out) if args.out else ROOT / "results" / cfg["experiment"]
    out.mkdir(parents=True, exist_ok=True)

    stations = [GroundStation(**s) for s in cfg["stations"]]
    t_start = datetime.fromisoformat(cfg["t_start_utc"])
    days = float(cfg["days"])

    tle_path = ROOT / cfg["tle_file"]
    sats_real = load_tle(tle_path, cfg["sat_prefix"], cfg["n_sat"])
    w = cfg["walker"]
    sats_walker = walker_star(w["n_planes"], w["sats_per_plane"], w["alt_km"], w["inc_deg"], t_start)
    write_tle(sats_walker, out / "walker_star.tle")

    stats_rows = []
    for tag, sats in (("planet", sats_real), ("walker", sats_walker)):
        df = compute_passes(sats, stations, t_start, days, cfg["min_elev_deg"])
        df.to_csv(out / f"passes_{tag}.csv", index=False)
        st = {"constellation": tag, **pass_stats(df, days)}
        stats_rows.append(st)
        print(f"[{tag}] {st['n_pass']} pass, {st['pass_per_sat_per_day']:.2f}/sat/ngày, "
              f"duration median {st['duration_median_s']:.0f}s "
              f"(p10 {st['duration_p10_s']:.0f}, p90 {st['duration_p90_s']:.0f}), "
              f"gap median {st['gap_median_s']/60:.0f} phút, contact {st['contact_fraction']*100:.2f}%")
    stats = pd.DataFrame(stats_rows)
    stats.to_csv(out / "pass_stats.csv", index=False)

    # Dung lượng cửa sổ theo rate — để định vị payload ở E1 so với "vừa khít"
    cap_rows = []
    dfp = pd.read_csv(out / "passes_planet.csv")
    for rd in cfg["link"]["rates_down_bps"]:
        link = Link(rd, rd * cfg["link"]["rate_up_ratio"], cfg["link"]["overhead_s"])
        caps = np.array([link.capacity_bytes(d)[0] for d in dfp.duration_s])
        cap_rows.append({
            "rate_down_bps": rd,
            "cap_down_median_B": int(np.median(caps)),
            "cap_down_p10_B": int(np.quantile(caps, 0.1)),
            "cap_down_p90_B": int(np.quantile(caps, 0.9)),
            "cap_up_median_B": int(np.median([link.capacity_bytes(d)[1] for d in dfp.duration_s])),
        })
    pd.DataFrame(cap_rows).to_csv(out / "capacity_table.csv", index=False)
    for r in cap_rows:
        print(f"[cap ] down {r['rate_down_bps']/1000:7.1f} kbps -> median {r['cap_down_median_B']/1024:8.1f} KiB/pass "
              f"(p10 {r['cap_down_p10_B']/1024:.1f}, p90 {r['cap_down_p90_B']/1024:.1f}); up median {r['cap_up_median_B']/1024:.1f} KiB")

    write_manifest(out, cfg["experiment"], cfg, extra={
        "tle_sha256": sha256_file(tle_path),
        "tle_file": cfg["tle_file"],
        "sats_real": [s[0] for s in sats_real],
        "norad_ids": [int(s[1][2:7]) for s in sats_real],
        "walker_tle_sha256": sha256_file(out / "walker_star.tle"),
        "pass_stats": stats_rows,
        "outputs": sorted(p.name for p in out.iterdir() if p.is_file()),
    })
    print(f"Đã ghi -> {out}")


if __name__ == "__main__":
    main()
