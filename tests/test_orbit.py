"""Sanity hình học (không phải kết quả): pass SSO ~500 km, ngưỡng 10°, dài vài phút."""

from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.orbit.linkbudget import Link
from src.orbit.tle import load_tle, walker_star
from src.orbit.visibility import GroundStation, compute_passes

TLE = sorted(Path("data/tle").glob("planet_*.txt"))[-1]


def test_load_tle_deterministic_order():
    a = load_tle(TLE, "FLOCK", 5)
    b = load_tle(TLE, "FLOCK", 5)
    assert [s[0] for s in a] == [s[0] for s in b]
    ids = [int(s[1][2:7]) for s in a]
    assert ids == sorted(ids)


def test_pass_duration_plausible():
    sats = load_tle(TLE, "FLOCK", 3)
    gs = [GroundStation("svalbard", 78.23, 15.39, 450)]
    df = compute_passes(sats, gs, datetime(2026, 9, 18, tzinfo=timezone.utc), 1.0, 10.0)
    assert len(df) > 10
    med = np.median(df.duration_s)
    assert 120 < med < 600, med
    assert (df.max_elev_deg >= 10 - 1e-6).all()
    assert (df.t_set > df.t_rise).all()


def test_walker_star_exports_valid_tle():
    sats = walker_star(2, 3, 550.0, 97.6, datetime(2026, 9, 18, tzinfo=timezone.utc))
    assert len(sats) == 6
    assert all(l1.startswith("1 ") and l2.startswith("2 ") for _, l1, l2 in sats)
    gs = [GroundStation("eq", 0.0, 0.0, 0)]
    df = compute_passes(sats, gs, datetime(2026, 9, 18, tzinfo=timezone.utc), 1.0, 10.0)
    assert len(df) > 0


def test_link_capacity():
    lk = Link(2400, 600, 10.0)
    assert lk.capacity_bytes(10.0) == (0, 0)
    assert lk.capacity_bytes(110.0) == (30000, 7500)
