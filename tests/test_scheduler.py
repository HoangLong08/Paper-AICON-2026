"""Scheduler chọn mức fidelity cao nhất vừa dung lượng; permuted/oracle dùng đúng trường."""

from src.compress.codec import payload_bytes
from src.compress.scheduler import PassCtx, build_scheduler
from src.orbit.linkbudget import Link

N = 20000
LINK = Link(rate_down_bps=2400, rate_up_bps=600, overhead_s=10.0)


def _ctx(true, pred, perm, direction="down"):
    return PassCtx(true, pred, perm, LINK, direction)


def test_window_aware_picks_highest_fitting_level():
    sched = build_scheduler("window_aware")
    for d in (40, 100, 200, 400, 800):
        lv = sched.choose(N, _ctx(d, d, d))
        cap = LINK.capacity_bytes(d)[0]
        if lv is None:
            assert payload_bytes(__import__("src.compress.codec", fromlist=["LEVELS"]).LEVELS[-1], N) > cap
        else:
            assert payload_bytes(lv, N) <= cap
            # không có mức fidelity cao hơn nào cũng vừa
            from src.compress.codec import LEVELS
            i = LEVELS.index(lv)
            assert all(payload_bytes(LEVELS[j], N) > cap for j in range(i))


def test_uncompressed_fits_only_long_pass():
    sched = build_scheduler("window_aware")
    lv_long = sched.choose(N, _ctx(400, 400, 400))
    lv_short = sched.choose(N, _ctx(120, 120, 120))
    assert lv_long.name == "none"
    assert lv_short.name != "none"


def test_oracle_uses_true_permuted_uses_perm():
    o = build_scheduler("oracle")
    p = build_scheduler("permuted")
    w = build_scheduler("window_aware")
    ctx = _ctx(true=400, pred=100, perm=60)
    assert o.choose(N, ctx).name == "none"
    assert w.choose(N, ctx).name != "none"
    assert payload_bytes(p.choose(N, ctx), N) <= LINK.capacity_bytes(60)[0]


def test_margin_is_conservative():
    w0, w10 = build_scheduler("window_aware"), build_scheduler("window_aware_m10")
    ctx = _ctx(290, 290, 290)  # cap ≈ 84 KB > 80 KB: none vừa khít
    assert w0.choose(N, ctx).name == "none"
    assert w10.choose(N, ctx).name != "none"


def test_fixed_and_none():
    assert build_scheduler("none_drop").choose(N, _ctx(30, 30, 30)).name == "none"
    assert build_scheduler("fixed_topk5_q4").choose(N, _ctx(30, 30, 30)).name == "topk5_q4"
