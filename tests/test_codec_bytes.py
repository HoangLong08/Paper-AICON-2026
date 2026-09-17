"""Byte của codec phải khớp tính tay; nén là thao tác thật trên tensor."""

import torch

from src.compress.codec import (HEADER_BYTES, LEVELS, LEVEL_BY_NAME, ErrorFeedback,
                                encode_decode, payload_bytes, rel_error)


def test_payload_bytes_hand_computed():
    n = 20000
    assert payload_bytes(LEVEL_BY_NAME["none"], n) == HEADER_BYTES + 4 * n
    assert payload_bytes(LEVEL_BY_NAME["q8"], n) == HEADER_BYTES + n
    # topk20_q8: 4000 giá trị 1 byte + 4000 chỉ số 2 byte (n ≤ 65536)
    assert payload_bytes(LEVEL_BY_NAME["topk20_q8"], n) == HEADER_BYTES + 4000 + 8000
    # topk5_q4: 1000 giá trị 4 bit = 500 byte + 1000 chỉ số 2 byte
    assert payload_bytes(LEVEL_BY_NAME["topk5_q4"], n) == HEADER_BYTES + 500 + 2000
    # n > 65536 -> chỉ số 4 byte
    n2 = 80000
    assert payload_bytes(LEVEL_BY_NAME["topk10_q4"], n2) == HEADER_BYTES + 4000 + 8000 * 4


def test_levels_monotone_fidelity():
    n = 20000
    sizes = [payload_bytes(lv, n) for lv in LEVELS]
    assert sizes == sorted(sizes, reverse=True), "LEVELS phải xếp theo byte giảm dần"
    torch.manual_seed(0)
    d = torch.randn(n)
    errs = [rel_error(d, lv) for lv in LEVELS]
    assert errs[0] == 0.0
    assert all(e2 >= e1 - 1e-6 for e1, e2 in zip(errs, errs[1:]))


def test_topk_keeps_exactly_k():
    d = torch.randn(1000)
    out = encode_decode(d, LEVEL_BY_NAME["topk5_q4"])
    assert int((out != 0).sum()) <= 50


def test_error_feedback_converges_in_sum():
    """Tổng các bản đã gửi qua EF ≈ tổng delta gốc (residual không mất)."""
    torch.manual_seed(1)
    ef = ErrorFeedback(500)
    lv = LEVEL_BY_NAME["topk10_q4"]
    total_true, total_sent = torch.zeros(500), torch.zeros(500)
    for _ in range(200):
        d = torch.randn(500) * 0.1
        total_true += d
        total_sent += ef.compress(d, lv)
    gap = (total_true - total_sent).norm() / total_true.norm()
    assert gap < 0.3, f"EF residual quá lớn: {gap:.3f}"
