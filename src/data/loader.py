"""Nạp cache đặc trưng (thật) hoặc sinh synthetic (CHỈ smoke-test cấu trúc).

Số từ synthetic KHÔNG BAO GIỜ là kết quả (CLAUDE.md paper #4 §5.4). Manifest
của run synthetic ghi `synthetic: true` và mọi bảng phía sau gắn [PLACEHOLDER].
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from src.data.eurosat import load_cache


def load_features(path: str | Path | None, synthetic_n: int = 0, seed: int = 0) -> dict:
    if path and Path(path).exists():
        z = load_cache(path)
        return {"X": z["X"].astype(np.float32), "y": z["y"].astype(np.int64),
                "split": z["split"].astype(str), "synthetic": False, "path": str(path)}
    if not synthetic_n:
        raise FileNotFoundError(f"không thấy cache {path}; dùng --synthetic N để smoke-test")
    rng = np.random.default_rng(seed)
    n_classes, d = 10, 512
    centers = rng.normal(0, 1.0, (n_classes, d)).astype(np.float32)
    y = rng.integers(0, n_classes, synthetic_n)
    X = (centers[y] + rng.normal(0, 2.5, (synthetic_n, d))).astype(np.float32)
    split = np.array(["train"] * synthetic_n, dtype=object)
    idx = rng.permutation(synthetic_n)
    split[idx[: int(0.15 * synthetic_n)]] = "test"
    split[idx[int(0.15 * synthetic_n): int(0.30 * synthetic_n)]] = "val"
    return {"X": X, "y": y, "split": split.astype(str), "synthetic": True, "path": None}


def split_tensors(feat: dict) -> dict[str, tuple[torch.Tensor, torch.Tensor]]:
    out = {}
    for s in ("train", "val", "test"):
        m = feat["split"] == s
        out[s] = (torch.from_numpy(feat["X"][m]), torch.from_numpy(feat["y"][m]))
    return out
