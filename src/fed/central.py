"""Huấn luyện TẬP TRUNG một head trên cache đặc trưng (E1 / E1b).

Tách từ vòng lặp của scripts/run_models.py để chạy được như một job trong plan
journal (cùng pool, cùng ghim số học). Cùng `train_epochs` với nhánh FL.
Chọn epoch theo val acc, báo test tại epoch đó.
"""

from __future__ import annotations

import copy
import time

import pandas as pd

from src.fed.train import evaluate, set_seed, train_epochs
from src.models.budget import fp32_bytes, match
from src.models.heads import build_head, count_params


def head_kw(run: dict) -> dict:
    """Tham số riêng của họ head (E1b: n_freq của QI-KAN)."""
    return {"n_freq": int(run["n_freq"])} if run.get("family") == "qikan" and run.get("n_freq") else {}


def train_central(run: dict, seed: int, T: dict, n_classes: int, in_dim: int = 512) -> dict:
    """`run`: family, budget, epochs, lr, weight_decay, batch_size[, n_freq].
    Trả về {"curve": DataFrame theo epoch, "summary": dict}."""
    (Xtr, ytr), (Xva, yva), (Xte, yte) = T["train"], T["val"], T["test"]
    kw = head_kw(run)
    m = match(run["family"], run["budget"], in_dim=in_dim, n_classes=n_classes, **kw)
    set_seed(seed)
    net = build_head(run["family"], in_dim, n_classes, m["width"], **kw)
    n = count_params(net)
    best, best_state, t_ep, curve = (-1.0, -1), None, [], []
    t_wall = time.time()
    for ep in range(int(run["epochs"])):
        t0 = time.time()
        train_epochs(net, Xtr, ytr, 1, run, seed * 1000 + ep)
        t_ep.append(time.time() - t0)
        va = evaluate(net, Xva, yva)
        curve.append({"epoch": ep, "val_acc": va["acc"]})
        if va["acc"] > best[0]:
            best, best_state = (va["acc"], ep), copy.deepcopy(net.state_dict())
    net.load_state_dict(best_state)
    te = evaluate(net, Xte, yte)
    summary = {"width": m["width"], "params": n, "bytes_fp32": fp32_bytes(n), "best_epoch": best[1],
               "val_acc": best[0], "test_acc": te["acc"], "test_f1": te["macro_f1"],
               "sec_per_epoch": sum(t_ep) / len(t_ep), "wall_s": time.time() - t_wall}
    return {"curve": pd.DataFrame(curve), "summary": summary}
