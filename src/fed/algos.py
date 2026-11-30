"""Tổng hợp phía server: FedAvg (đồng bộ), FedProx (đồng bộ + prox ở client),
FedBuff (bất đồng bộ có buffer, Nguyen et al. AISTATS 2022, arXiv 2106.06639).

Server nhận các delta đã qua codec (`sent`), kèm `base_version` = phiên bản
global mà client đã train từ đó, và `n_k` = số mẫu client.

  FedAvg/FedProx: gom delta có base_version == version hiện tại; khi số client
     đã báo ≥ sync_min_frac·N thì g += Σ n_k δ_k / Σ n_k, version += 1. Delta từ
     phiên bản cũ hơn bị bỏ (client lỡ vòng). Không đợi 100 % vì một client kẹt
     liên kết sẽ khoá cả hệ thống — chuẩn "straggler drop".
  FedBuff: buffer K; khi đủ K: g += η_g · (1/K) Σ s(τ_k) δ_k, τ_k = version −
     base_version, s(τ) = 1/√(1+τ) (tuỳ chọn polynomial của bài gốc), version += 1.
     `staleness_weight: none` (ablation journal C2) đặt s(τ) = 1.
"""

from __future__ import annotations

import math

import torch


class Server:
    def __init__(self, g0: torch.Tensor, n_clients: int, cfg: dict):
        self.g = g0.clone()
        self.version = 0
        self.n_clients = n_clients
        self.algo = cfg["algo"]
        self.cfg = cfg
        self.buffer: list[tuple[torch.Tensor, int, int]] = []  # (delta, base_version, n_k)
        self.n_aggregations = 0
        self.n_dropped_stale = 0
        self.staleness_log: list[int] = []

    def receive(self, delta: torch.Tensor, base_version: int, n_k: int) -> bool:
        """Trả về True nếu vừa kích hoạt một lần tổng hợp."""
        tau = self.version - base_version
        self.staleness_log.append(tau)
        if self.algo in ("fedavg", "fedprox"):
            if base_version != self.version:
                self.n_dropped_stale += 1
                return False
            self.buffer.append((delta, base_version, n_k))
            if len(self.buffer) >= math.ceil(self.cfg["sync_min_frac"] * self.n_clients):
                tot = sum(n for _, _, n in self.buffer)
                self.g += sum(n * d for d, _, n in self.buffer) / tot
                self._bump()
                return True
            return False
        if self.algo == "fedbuff":
            self.buffer.append((delta, base_version, n_k))
            if len(self.buffer) >= self.cfg["buffer_k"]:
                K = len(self.buffer)
                sw = self.cfg.get("staleness_weight", "sqrt")   # ablation C2 (journal)
                if sw == "sqrt":
                    agg = sum(d / math.sqrt(1.0 + (self.version - bv)) for d, bv, _ in self.buffer) / K
                elif sw == "none":
                    agg = sum(d for d, _, _ in self.buffer) / K
                else:
                    raise ValueError(f"staleness_weight {sw!r}")
                self.g += self.cfg["server_lr"] * agg
                self._bump()
                return True
            return False
        raise ValueError(self.algo)

    def _bump(self):
        self.buffer.clear()
        self.version += 1
        self.n_aggregations += 1
