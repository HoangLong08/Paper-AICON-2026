"""Sim: tất định theo seed; oracle ≡ window_aware khi σ=0; none_drop không bao giờ nén."""

import json

import numpy as np
import pandas as pd
import torch

from src.data.loader import load_features, split_tensors
from src.data.partition import dirichlet
from src.fed.sim import run_simulation
from src.fed.train import set_seed
from src.models.heads import build_head

BASE = dict(days=0.5, eval_every_s=3600, algo="fedbuff", buffer_k=2, server_lr=1.0, sync_min_frac=0.8,
            local_epochs=1, lr=1e-3, batch_size=64, rate_down_bps=2400, rate_up_bps=600, overhead_s=10.0,
            duration_noise_s=0.0, scheduler="window_aware")


def _setup(seed=0, n_sat=4):
    feat = load_features(None, synthetic_n=800, seed=0)
    T = split_tensors(feat)
    (Xtr, ytr), (Xte, yte) = T["train"], T["test"]
    names = [f"S{i}" for i in range(n_sat)]
    parts = dirichlet(ytr.numpy(), n_sat, 1.0, seed)
    data = {s: (Xtr[p], ytr[p]) for s, p in zip(names, parts)}
    rng = np.random.default_rng(0)
    rows = []
    t = 0.0
    for k in range(60):
        t += rng.uniform(600, 1800)
        d = rng.uniform(60, 420)
        rows.append({"sat": names[k % n_sat], "gs": "g", "t_rise": t, "t_set": t + d, "duration_s": d, "max_elev_deg": 40})
    return pd.DataFrame(rows), data, Xte, yte


def _run(sched, seed=0, **kw):
    passes, data, Xte, yte = _setup(seed)
    set_seed(seed)
    model = build_head("mlp", 512, 10, 8)
    cfg = {**BASE, "scheduler": sched, **kw}
    return run_simulation(passes, data, Xte, yte, model, cfg, seed)


def test_deterministic():
    a = _run("window_aware")["curve"]
    b = _run("window_aware")["curve"]
    assert np.allclose(a.acc, b.acc)


def test_oracle_equals_window_aware_without_noise():
    a = _run("window_aware")["summary"]
    b = _run("oracle")["summary"]
    assert a["acc_final"] == b["acc_final"] and a["bytes_down"] == b["bytes_down"]


def test_none_drop_only_uses_none_level():
    s = _run("none_drop")["summary"]
    assert set(s["level_hist"]) <= {"none"}
    assert s["down_ok"] <= s["down_try"]


def test_window_aware_delivers_more_than_none_at_low_rate():
    a = _run("window_aware", rate_down_bps=1200, rate_up_bps=300)["summary"]
    b = _run("none_drop", rate_down_bps=1200, rate_up_bps=300)["summary"]
    assert a["down_ok"] >= b["down_ok"] and a["up_ok"] >= b["up_ok"]
