"""Bộ chọn mức nén theo cửa sổ — C1 và các đối chứng của nó.

Giao diện: `scheduler.choose(n_params, cap_bytes, ctx) -> Level | None`
(None = không gửi gì ở pass này). `ctx` mang thông tin về pass hiện tại:
  ctx.duration_true_s   độ dài thật (dùng bởi oracle và để tính cap thật)
  ctx.duration_pred_s   độ dài dự báo (SGP4 từ TLE; = true khi không tiêm nhiễu)
  ctx.duration_perm_s   độ dài của MỘT PASS KHÁC trong lịch (hoán vị theo seed)
  ctx.link              Link (rate, overhead) để đổi duration -> byte

Các scheduler:
  none_drop     luôn "none"; nếu không lọt thì pass đó mất trắng (baseline
                "không nén")
  fixed_<level> luôn một mức; không lọt thì mất
  window_aware  C1: dung lượng dự báo = link.capacity(duration_pred·(1−margin));
                chọn mức fidelity cao nhất có payload ≤ dung lượng dự báo
  oracle        như window_aware nhưng dùng duration_true, margin 0 (cận trên)
  permuted      như window_aware nhưng dùng duration_perm — control E5a: nếu
                vẫn "thắng" thì cơ chế dự báo cửa sổ không có nghĩa

Việc pass CÓ THÀNH CÔNG hay không luôn được sim quyết bằng dung lượng THẬT
(duration_true), không phải dung lượng dự báo. Một scheduler đoán sai sẽ mất pass.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.compress.codec import LADDERS, LEVEL_BY_NAME, Level, payload_bytes
from src.orbit.linkbudget import Link


@dataclass
class PassCtx:
    duration_true_s: float
    duration_pred_s: float
    duration_perm_s: float
    link: Link
    direction: str  # "down" | "up"


def _cap(link: Link, duration_s: float, direction: str) -> int:
    down, up = link.capacity_bytes(duration_s)
    return down if direction == "down" else up


def _best_fitting(n_params: int, cap: int, ladder: str = "prereg") -> Level | None:
    for lv in LADDERS[ladder]:  # fidelity giảm dần
        if payload_bytes(lv, n_params) <= cap:
            return lv
    return None


class Scheduler:
    name = "base"
    ladder = "prereg"

    def choose(self, n_params: int, ctx: PassCtx) -> Level | None:
        raise NotImplementedError


class NoneDrop(Scheduler):
    name = "none_drop"

    def choose(self, n_params, ctx):
        return LEVEL_BY_NAME["none"]


class Fixed(Scheduler):
    def __init__(self, level: str):
        self.level = LEVEL_BY_NAME[level]
        self.name = f"fixed_{level}"

    def choose(self, n_params, ctx):
        return self.level


class WindowAware(Scheduler):
    name = "window_aware"

    def __init__(self, margin: float = 0.0, ladder: str = "prereg"):
        self.margin, self.ladder = margin, ladder
        if margin:
            self.name = f"window_aware_m{int(round(margin*100)):02d}"

    def choose(self, n_params, ctx):
        cap = _cap(ctx.link, ctx.duration_pred_s * (1.0 - self.margin), ctx.direction)
        return _best_fitting(n_params, cap, self.ladder)


class Oracle(Scheduler):
    name = "oracle"

    def __init__(self, ladder: str = "prereg"):
        self.ladder = ladder

    def choose(self, n_params, ctx):
        return _best_fitting(n_params, _cap(ctx.link, ctx.duration_true_s, ctx.direction), self.ladder)


class Permuted(Scheduler):
    name = "permuted"

    def __init__(self, ladder: str = "prereg"):
        self.ladder = ladder

    def choose(self, n_params, ctx):
        return _best_fitting(n_params, _cap(ctx.link, ctx.duration_perm_s, ctx.direction), self.ladder)


def build_scheduler(name: str, ladder: str = "prereg", margin: float | None = None) -> Scheduler:
    """`ladder`: khoá của `LADDERS` ('prereg' E2–E5; 'ext' E6 thăm dò; 'dense',
    'skip_q4', 'skip_q8' ablation journal). Mức cố định không phụ thuộc thang.
    `margin` (journal, float): biên an toàn của window_aware; hậu tố `_mNN` cũ
    vẫn đọc được. Hai cách cùng lúc thì lỗi (tránh mơ hồ)."""
    if ladder not in LADDERS:
        raise ValueError(f"ladder {ladder!r} không có; có: {sorted(LADDERS)}")
    if name == "none_drop":
        return NoneDrop()
    if name.startswith("fixed_"):
        return Fixed(name[len("fixed_"):])
    if name == "window_aware":
        return WindowAware(margin=float(margin or 0.0), ladder=ladder)
    if margin:
        raise ValueError(f"margin chỉ áp cho window_aware, không cho {name!r}")
    if name.startswith("window_aware_m"):
        return WindowAware(margin=int(name[len("window_aware_m"):]) / 100, ladder=ladder)
    if name == "oracle":
        return Oracle(ladder=ladder)
    if name == "permuted":
        return Permuted(ladder=ladder)
    raise ValueError(f"scheduler {name!r} không có")
