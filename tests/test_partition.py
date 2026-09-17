"""Phân hoạch: đủ mẫu, không trùng, không mất; alpha nhỏ lệch hơn alpha lớn; split không rò."""

import numpy as np
import pandas as pd

from src.data.eurosat import stratified_split
from src.data.partition import dirichlet, geo_kmeans, partition_summary


def test_dirichlet_is_a_partition():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 10, 5000)
    parts = dirichlet(y, 20, 0.5, seed=1)
    allidx = np.concatenate(parts)
    assert len(allidx) == len(y)
    assert len(np.unique(allidx)) == len(y)
    assert min(len(p) for p in parts) >= 20


def test_dirichlet_skew_ordering():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 10, 20000)
    j = {a: partition_summary(y, dirichlet(y, 20, a, seed=3))["jsd_mean"] for a in (0.1, 0.5, 1.0, float("inf"))}
    assert j[0.1] > j[0.5] > j[1.0] > j[float("inf")]
    assert j[float("inf")] < 0.01


def test_dirichlet_deterministic():
    y = np.random.default_rng(0).integers(0, 10, 3000)
    a = dirichlet(y, 10, 0.3, seed=7)
    b = dirichlet(y, 10, 0.3, seed=7)
    assert all(np.array_equal(x, z) for x, z in zip(a, b))


def test_geo_kmeans_partition():
    rng = np.random.default_rng(0)
    lat, lon = rng.uniform(35, 70, 2000), rng.uniform(-10, 30, 2000)
    parts = geo_kmeans(lat, lon, 20, seed=0)
    allidx = np.concatenate(parts)
    assert len(np.unique(allidx)) == 2000


def test_stratified_split_no_overlap_and_ratio():
    df = pd.DataFrame({"y": np.repeat(np.arange(10), 300)})
    s = stratified_split(df, seed=0)
    vc = s.value_counts()
    assert vc["test"] == 450 and vc["val"] == 450 and vc["train"] == 2100
    per_class_test = df[s == "test"].y.value_counts()
    assert per_class_test.min() == per_class_test.max() == 45
