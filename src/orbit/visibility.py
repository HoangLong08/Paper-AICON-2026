"""Lịch cửa sổ nhìn thấy vệ tinh–trạm mặt đất bằng Skyfield/SGP4.

Đây là C3 (harness mở thay STK): TLE → `EarthSatellite` → `find_events()` với
ngưỡng cao độ → bảng pass. Chỉ hình học tất định; **không** fading, không nhiễu,
không beam scheduling (Limitations).

Timescale dùng `builtin=True` để không cần mạng và để cùng một TLE cho cùng một
lịch trên mọi máy (sai số UT1–UTC vài trăm ms không đáng kể so với bước 30 s).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from skyfield.api import EarthSatellite, load, wgs84


@dataclass(frozen=True)
class GroundStation:
    name: str
    lat_deg: float
    lon_deg: float
    alt_m: float = 0.0


def compute_passes(
    sats: list[tuple[str, str, str]],
    stations: list[GroundStation],
    t_start: datetime,
    days: float,
    min_elev_deg: float = 10.0,
) -> pd.DataFrame:
    """Một dòng / pass: sat, gs, t_rise, t_set (giây kể từ t_start), duration_s, max_elev_deg.

    `find_events` trả về chuỗi rise(0)/culminate(1)/set(2); pass đang dở ở hai
    đầu khoảng bị cắt bỏ để duration luôn là độ dài thật.
    """
    ts = load.timescale(builtin=True)
    t_start = t_start.astimezone(timezone.utc)
    t0 = ts.from_datetime(t_start)
    t1 = ts.from_datetime(t_start + timedelta(days=days))
    rows = []
    for name, l1, l2 in sats:
        sat = EarthSatellite(l1, l2, name, ts)
        for gs in stations:
            topos = wgs84.latlon(gs.lat_deg, gs.lon_deg, elevation_m=gs.alt_m)
            times, events = sat.find_events(topos, t0, t1, altitude_degrees=min_elev_deg)
            rise = None
            peak = float("nan")
            for t, e in zip(times, events):
                if e == 0:
                    rise, peak = t, float("nan")
                elif e == 1 and rise is not None:
                    alt, _, _ = (sat - topos).at(t).altaz()
                    peak = float(alt.degrees)
                elif e == 2 and rise is not None:
                    tr = (rise.utc_datetime() - t_start).total_seconds()
                    tset = (t.utc_datetime() - t_start).total_seconds()
                    rows.append({
                        "sat": name, "gs": gs.name,
                        "t_rise": tr, "t_set": tset,
                        "duration_s": tset - tr, "max_elev_deg": peak,
                    })
                    rise = None
    df = pd.DataFrame(rows, columns=["sat", "gs", "t_rise", "t_set", "duration_s", "max_elev_deg"])
    return df.sort_values(["t_rise", "sat", "gs"]).reset_index(drop=True)


def pass_stats(df: pd.DataFrame, days: float) -> dict:
    """Thống kê mô tả cho Bảng 1: phân bố độ dài pass, số pass/vệ tinh/ngày, thời gian chờ."""
    n_sat = df.sat.nunique()
    gaps = []
    for _, g in df.groupby("sat"):
        t = np.sort(g.t_rise.to_numpy())
        if len(t) > 1:
            gaps.extend(np.diff(t).tolist())
    gaps = np.asarray(gaps) if gaps else np.asarray([np.nan])
    d = df.duration_s.to_numpy()
    return {
        "n_pass": int(len(df)),
        "n_sat": int(n_sat),
        "n_gs": int(df.gs.nunique()),
        "pass_per_sat_per_day": float(len(df) / max(n_sat, 1) / days),
        "duration_median_s": float(np.median(d)),
        "duration_p10_s": float(np.quantile(d, 0.10)),
        "duration_p90_s": float(np.quantile(d, 0.90)),
        "duration_min_s": float(d.min()),
        "duration_max_s": float(d.max()),
        "gap_median_s": float(np.nanmedian(gaps)),
        "gap_p90_s": float(np.nanquantile(gaps, 0.90)),
        "contact_fraction": float(d.sum() / (days * 86400 * max(n_sat, 1))),
    }
