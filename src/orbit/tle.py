"""Nạp TLE thật (snapshot CelesTrak) và sinh chòm Walker-Star tổng hợp.

Hai nguồn hình học, cùng một giao diện: list[(name, line1, line2)].

- `load_tle(path, prefix, n)`: chọn `n` vệ tinh có tên bắt đầu bằng `prefix`,
  theo **NORAD ID tăng dần** — tiêu chí tất định, không "chọn tay" vệ tinh đẹp.
- `walker_star(...)`: chòm Walker-Star (mặt phẳng cực, RAAN rải đều trên 180°)
  giống kịch bản của Kim, Svoboda, Lane 2025 (arXiv 2511.14889). Xuất TLE qua
  `sgp4.exporter` để đi qua đúng một đường SGP4 như TLE thật.
"""

from __future__ import annotations

import hashlib
import math
from datetime import datetime, timezone
from pathlib import Path

from sgp4.api import Satrec, WGS72
from sgp4 import exporter

MU_EARTH_KM3_S2 = 398600.4418
R_EARTH_KM = 6378.137


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_tle_file(path: str | Path) -> list[tuple[str, str, str]]:
    lines = [ln.rstrip() for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if len(lines) % 3:
        raise ValueError(f"{path}: số dòng {len(lines)} không chia hết cho 3")
    return [(lines[i].strip(), lines[i + 1], lines[i + 2]) for i in range(0, len(lines), 3)]


def norad_id(line1: str) -> int:
    return int(line1[2:7])


def load_tle(path: str | Path, prefix: str = "FLOCK", n: int = 20) -> list[tuple[str, str, str]]:
    sats = [s for s in read_tle_file(path) if s[0].upper().startswith(prefix.upper())]
    if len(sats) < n:
        raise ValueError(f"chỉ có {len(sats)} vệ tinh tiền tố {prefix!r}, cần {n}")
    sats.sort(key=lambda s: norad_id(s[1]))
    return sats[:n]


def _jd_from_datetime(dt: datetime) -> float:
    """Julian date (UTC) — công thức Meeus, đủ chính xác cho epoch TLE."""
    y, m = dt.year, dt.month
    d = dt.day + (dt.hour + (dt.minute + dt.second / 60) / 60) / 24
    if m <= 2:
        y, m = y - 1, m + 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def walker_star(
    n_planes: int,
    sats_per_plane: int,
    alt_km: float,
    inc_deg: float,
    epoch: datetime,
    phasing: int = 1,
    name_prefix: str = "WALKER",
) -> list[tuple[str, str, str]]:
    """Walker-Star i:T/P/F. RAAN rải đều trên 180° (star), anomaly rải đều trong
    mặt phẳng, lệch pha giữa mặt phẳng = F·360/T. Quỹ đạo tròn."""
    epoch = epoch.astimezone(timezone.utc)
    jd = _jd_from_datetime(epoch)
    epoch_year = epoch.year % 100
    doy = (epoch - datetime(epoch.year, 1, 1, tzinfo=timezone.utc)).total_seconds() / 86400 + 1
    a_km = R_EARTH_KM + alt_km
    n_rad_min = math.sqrt(MU_EARTH_KM3_S2 / a_km**3) * 60.0
    total = n_planes * sats_per_plane
    out = []
    k = 0
    for p in range(n_planes):
        raan = math.radians(180.0 * p / n_planes)
        for j in range(sats_per_plane):
            ma = math.radians((360.0 * j / sats_per_plane + 360.0 * phasing * p / total) % 360.0)
            sat = Satrec()
            sat.sgp4init(
                WGS72, "i", 90000 + k, jd - 2433281.5,
                0.0, 0.0, 0.0,                 # bstar, ndot, nddot
                1e-6, 0.0, math.radians(inc_deg), ma, n_rad_min, raan,
            )
            # sgp4init không điền epoch year/day cho exporter -> đặt tay
            sat.epochyr, sat.epochdays = epoch_year, doy
            l1, l2 = exporter.export_tle(sat)
            out.append((f"{name_prefix}-{p}-{j}", l1, l2))
            k += 1
    return out


def write_tle(sats: list[tuple[str, str, str]], path: str | Path) -> None:
    Path(path).write_text("".join(f"{n}\n{l1}\n{l2}\n" for n, l1, l2 in sats), encoding="utf-8")
