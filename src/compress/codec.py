"""Codec nén vector tham số, với `payload_bytes()` tính CHÍNH XÁC theo byte.

Mỗi mức nén là một `Level(name, topk_frac, bits)`; thứ tự trong `LEVELS` là
thứ tự fidelity giảm dần (mức trước giữ nhiều thông tin hơn mức sau). Scheduler
chọn mức fidelity cao nhất có payload lọt dung lượng cửa sổ.

Byte đếm:
  - giá trị: n_kept × bits / 8 (fp32 = 32 bit; q8 / q4 = lượng tử hoá tuyến
    tính đối xứng với một scale fp32 cho cả vector)
  - chỉ số (khi top-k): n_kept × index_bits / 8, index_bits = 16 nếu n ≤ 65 536,
    ngược lại 32
  - header: 4 byte scale (nếu lượng tử) + 4 byte n_kept + 4 byte version
Không có "×0,5 ước lượng". Lượng tử hoá và top-k là thao tác thật trên tensor,
sai số thật đi vào mô phỏng.

Error feedback (Seide et al. 2014; Stich et al. 2018): client giữ residual
r = Δ − decode(encode(Δ)) và cộng vào Δ vòng sau — chuẩn với top-k. Server cũng
giữ residual cho chiều uplink (delta global nén).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch

HEADER_BYTES = 12


@dataclass(frozen=True)
class Level:
    name: str
    topk_frac: float  # 1.0 = giữ hết
    bits: int         # 32 | 8 | 4

    @property
    def is_dense(self) -> bool:
        return self.topk_frac >= 1.0


# Chỉ giữ các mức KHÔNG bị thống trị (byte giảm nghiêm ngặt theo thứ tự):
# topk50_q8 = 30 KB/20k tham số > q8 = 20 KB mà fidelity thấp hơn -> loại.
LEVELS: list[Level] = [
    Level("none", 1.0, 32),
    Level("q8", 1.0, 8),
    Level("topk20_q8", 0.20, 8),
    Level("topk10_q4", 0.10, 4),
    Level("topk5_q4", 0.05, 4),
    Level("topk2_q4", 0.02, 4),
]
# Thang MỞ RỘNG — chỉ cho E6 (preregistration Amendment 2, THĂM DÒ). Là BIÊN PARETO
# đo trên delta thật của QI-KAN 19,5k (byte, sai số tương đối):
#   none 81.460/0,000 · q8 20.374/0,010 · q4 10.193/0,178 · topk10_q4 5.102/0,749
#   · topk5_q4 2.557/0,849 · topk2_q4 1.030/0,925
# Bị LOẠI vì bị chi phối: topk20_q8 (12.228 B, 0,591 — đắt hơn và tệ hơn q4),
# q2 (5.103 B, 0,951 — cùng giá topk10_q4 nhưng tệ hơn).
# E2–E5 giữ nguyên thang preregister ở trên, không chạy lại.
LEVELS_EXT: list[Level] = [
    Level("none", 1.0, 32),
    Level("q8", 1.0, 8),
    Level("q4", 1.0, 4),
    Level("topk10_q4", 0.10, 4),
    Level("topk5_q4", 0.05, 4),
    Level("topk2_q4", 0.02, 4),
]
LEVEL_Q2 = Level("q2", 1.0, 2)   # baseline cố định; trong thang chỉ có ở `dense` (journal)
# Thang ablation A1 của bản journal (preregistration Amendment 4, 30/11/2026):
#   dense    chỉ lượng tử hoá dày, không top-k: none > q8 > q4 > q2
#   skip_q4  none > q8 > q4, không lọt q4 thì BỎ pass (send-or-skip)
#   skip_q8  none > q8, không lọt q8 thì BỎ pass
LADDERS = {
    "prereg": LEVELS,
    "ext": LEVELS_EXT,
    "dense": [LEVELS[0], LEVELS[1], LEVELS_EXT[2], LEVEL_Q2],
    "skip_q4": [LEVELS[0], LEVELS[1], LEVELS_EXT[2]],
    "skip_q8": [LEVELS[0], LEVELS[1]],
}
LEVEL_BY_NAME = {lv.name: lv for lv in LEVELS + LEVELS_EXT + [LEVEL_Q2]}


def n_kept(level: Level, n: int) -> int:
    return n if level.is_dense else max(1, int(round(level.topk_frac * n)))


def payload_bytes(level: Level, n: int) -> int:
    k = n_kept(level, n)
    val = (k * level.bits + 7) // 8
    idx = 0 if level.is_dense else k * (2 if n <= 65536 else 4)
    return HEADER_BYTES + val + idx


def _quantize(v: torch.Tensor, bits: int) -> torch.Tensor:
    """Lượng tử hoá đối xứng, scale = max|v| / (2^(bits-1) − 1); trả về giá trị đã giải nén."""
    if bits >= 32:
        return v.clone()
    qmax = 2 ** (bits - 1) - 1
    scale = v.abs().max().clamp_min(1e-12) / qmax
    return torch.round(v / scale).clamp(-qmax, qmax) * scale


def encode_decode(delta: torch.Tensor, level: Level) -> torch.Tensor:
    """Trả về bản 'sau nén rồi giải nén' của `delta` (vector phẳng)."""
    if level.is_dense:
        return _quantize(delta, level.bits)
    k = n_kept(level, delta.numel())
    idx = torch.topk(delta.abs(), k).indices
    out = torch.zeros_like(delta)
    out[idx] = _quantize(delta[idx], level.bits)
    return out


class ErrorFeedback:
    """Residual tích luỹ cho một bên gửi (client hoặc server-per-client).

    `enabled=False` (ablation A3, journal): không giữ residual — gửi thẳng
    encode_decode(Δ); phần mất do nén bị bỏ hẳn."""

    def __init__(self, n: int, enabled: bool = True):
        self.residual = torch.zeros(n)
        self.enabled = enabled

    def compress(self, delta: torch.Tensor, level: Level) -> torch.Tensor:
        if not self.enabled:
            return encode_decode(delta, level)
        corrected = delta + self.residual
        sent = encode_decode(corrected, level)
        self.residual = corrected - sent
        return sent


def flatten(state: dict[str, torch.Tensor]) -> torch.Tensor:
    return torch.cat([v.detach().reshape(-1).float() for v in state.values()])


def unflatten(vec: torch.Tensor, like: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    out, i = {}, 0
    for k, v in like.items():
        n = v.numel()
        out[k] = vec[i : i + n].reshape(v.shape).to(v.dtype)
        i += n
    return out


def compression_ratio(level: Level, n: int) -> float:
    return payload_bytes(LEVEL_BY_NAME["none"], n) / payload_bytes(level, n)


def level_table(n: int) -> list[dict]:
    return [{"level": lv.name, "bytes": payload_bytes(lv, n), "ratio": compression_ratio(lv, n)} for lv in LEVELS]


def rel_error(delta: torch.Tensor, level: Level) -> float:
    d = encode_decode(delta, level)
    return float((delta - d).norm() / delta.norm().clamp_min(1e-12))


def as_numpy(v: torch.Tensor) -> np.ndarray:
    return v.detach().cpu().numpy()
