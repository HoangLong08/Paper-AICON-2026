"""Phân hoạch tập train cho N client (vệ tinh).

  dirichlet(alpha)  Hsu, Qi, Brown 2019 (arXiv 1909.06335): với mỗi lớp c, chia
                    chỉ số của lớp theo tỉ lệ q_c ~ Dir(alpha·1_N). alpha nhỏ =
                    lệch nặng; alpha = inf => IID (xáo trộn đều).
  geo(lat, lon, N)  phân hoạch ĐỊA LÝ: k-means N cụm trên (lat, lon) (seeded,
                    Lloyd thuần numpy), mỗi cụm là một client. Đây KHÔNG phải
                    gán theo vệt quỹ đạo từng vệ tinh (SSO 7 ngày phủ mọi nơi
                    nên gán theo vệt gần nhất ≈ ngẫu nhiên); là proxy cho "mỗi
                    vệ tinh/đối tác thu ảnh một vùng". Chỉ chạy khi E0b đọc
                    được toạ độ từ GeoTIFF.

Đầu ra thống nhất: list[np.ndarray] chỉ số (vào mảng train), mỗi client ≥ min_size.
"""

from __future__ import annotations

import numpy as np


def dirichlet(y: np.ndarray, n_clients: int, alpha: float, seed: int, min_size: int = 20) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    n_classes = int(y.max()) + 1
    for _attempt in range(100):
        parts: list[list[int]] = [[] for _ in range(n_clients)]
        for c in range(n_classes):
            idx = np.flatnonzero(y == c)
            rng.shuffle(idx)
            if np.isinf(alpha):
                q = np.full(n_clients, 1.0 / n_clients)
            else:
                q = rng.dirichlet(np.full(n_clients, alpha))
            cuts = (np.cumsum(q) * len(idx)).astype(int)[:-1]
            for k, chunk in enumerate(np.split(idx, cuts)):
                parts[k].extend(chunk.tolist())
        if min(len(p) for p in parts) >= min_size:
            return [np.array(sorted(p), dtype=np.int64) for p in parts]
    raise RuntimeError(f"Dirichlet alpha={alpha}: không đạt min_size={min_size} sau 100 lần")


def geo_kmeans(lat: np.ndarray, lon: np.ndarray, n_clients: int, seed: int, n_iter: int = 50) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    X = np.stack([lat, lon * np.cos(np.radians(lat))], axis=1)  # xấp xỉ đẳng cự
    cent = X[rng.choice(len(X), n_clients, replace=False)]
    for _ in range(n_iter):
        d = ((X[:, None, :] - cent[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for k in range(n_clients):
            m = lab == k
            if m.any():
                cent[k] = X[m].mean(0)
    d = ((X[:, None, :] - cent[None]) ** 2).sum(-1)
    lab = d.argmin(1)
    return [np.flatnonzero(lab == k).astype(np.int64) for k in range(n_clients)]


def partition_summary(y: np.ndarray, parts: list[np.ndarray], n_classes: int = 10) -> dict:
    """Mức lệch: trung bình JSD giữa phân bố lớp client và phân bố toàn cục."""
    glob = np.bincount(y, minlength=n_classes) / len(y)

    def kl(a, b):
        m = a > 0
        return float(np.sum(a[m] * np.log(a[m] / np.maximum(b[m], 1e-12))))

    jsds, sizes = [], []
    for p in parts:
        pk = np.bincount(y[p], minlength=n_classes) / max(len(p), 1)
        m = 0.5 * (pk + glob)
        jsds.append(0.5 * kl(pk, m) + 0.5 * kl(glob, m))
        sizes.append(len(p))
    return {
        "n_clients": len(parts),
        "size_min": int(min(sizes)), "size_median": float(np.median(sizes)), "size_max": int(max(sizes)),
        "jsd_mean": float(np.mean(jsds)), "jsd_max": float(np.max(jsds)),
    }
