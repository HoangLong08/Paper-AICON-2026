"""Khớp ngân sách tham số giữa các họ (control E5c, "QI chỉ là thêm tham số").

`match(family, budget)` trả về width sao cho |params − budget| nhỏ nhất, kèm
sai lệch tương đối. Test yêu cầu sai lệch ≤ 5 % ở mọi ô của lưới.
"""

from __future__ import annotations

from .heads import params_for_width


def match(family: str, budget: int, in_dim: int = 512, n_classes: int = 10, **kw) -> dict:
    if family == "linear":
        p = params_for_width(family, in_dim, n_classes, 0)
        return {"family": family, "width": 0, "params": p, "budget": budget, "rel_err": abs(p - budget) / budget}
    best = None
    for w in range(1, 20000):
        p = params_for_width(family, in_dim, n_classes, w, **kw)
        err = abs(p - budget)
        if best is None or err < best[0]:
            best = (err, w, p)
        if p > budget * 1.5:
            break
    err, w, p = best
    return {"family": family, "width": w, "params": p, "budget": budget, "rel_err": err / budget}


def fp32_bytes(n_params: int) -> int:
    return 4 * n_params
