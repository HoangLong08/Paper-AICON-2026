"""Huấn luyện cục bộ trên đặc trưng cache — port từ
4-/archive/ptbxl-fl/src/fed/train.py (set_seed, total_local_epochs, vòng
epoch), đổi sang CE đa lớp và thêm proximal term FedProx.

Mọi nhánh (centralized E1, local step trong FL) đi qua đúng một hàm
`train_epochs` với cùng optimizer / lr / batch — không có lợi thế do tuning lệch.
"""

from __future__ import annotations

import random

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from src.compress.codec import flatten, unflatten


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def total_local_epochs(rounds: int, local_epochs: int) -> int:
    """E*R — ngân sách epoch cục bộ, dùng chung cho FL và local-only."""
    return rounds * local_epochs


def _batches(n: int, bs: int, gen: torch.Generator):
    perm = torch.randperm(n, generator=gen)
    for i in range(0, n, bs):
        yield perm[i : i + bs]


def train_epochs(
    model: nn.Module,
    X: torch.Tensor,
    y: torch.Tensor,
    epochs: int,
    cfg: dict,
    seed: int,
    prox_mu: float = 0.0,
    prox_anchor: torch.Tensor | None = None,
) -> nn.Module:
    """`epochs` epoch Adam trên (X, y). Nếu prox_mu > 0: cộng μ/2·||w − w_g||²
    (FedProx, Li et al. 2020) với w_g = `prox_anchor` (vector phẳng)."""
    model.train()
    opt = torch.optim.Adam(model.parameters(), lr=cfg["lr"], weight_decay=cfg.get("weight_decay", 0.0))
    gen = torch.Generator().manual_seed(seed)
    params = [p for p in model.parameters() if p.requires_grad]
    for _ in range(epochs):
        for idx in _batches(len(X), cfg["batch_size"], gen):
            opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(model(X[idx]), y[idx])
            if prox_mu > 0 and prox_anchor is not None:
                w = torch.cat([p.reshape(-1) for p in params])
                loss = loss + 0.5 * prox_mu * ((w - prox_anchor) ** 2).sum()
            loss.backward()
            opt.step()
    return model


@torch.no_grad()
def evaluate(model: nn.Module, X: torch.Tensor, y: torch.Tensor, bs: int = 2048) -> dict:
    model.eval()
    preds = []
    for i in range(0, len(X), bs):
        preds.append(model(X[i : i + bs]).argmax(1))
    p = torch.cat(preds)
    acc = float((p == y).float().mean())
    n_classes = int(y.max()) + 1
    f1s = []
    for c in range(n_classes):
        tp = int(((p == c) & (y == c)).sum())
        fp = int(((p == c) & (y != c)).sum())
        fn = int(((p != c) & (y == c)).sum())
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return {"acc": acc, "macro_f1": float(np.mean(f1s))}


def get_vec(model: nn.Module) -> torch.Tensor:
    return flatten(model.state_dict())


def set_vec(model: nn.Module, vec: torch.Tensor) -> None:
    model.load_state_dict(unflatten(vec, model.state_dict()))
