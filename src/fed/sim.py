"""Mô phỏng FL theo lịch pass — mọi thứ xảy ra khi và chỉ khi có cửa sổ.

Mỗi vệ tinh s giữ: bản global đang có (`held`, phiên bản `held_version`) và một
update đang chờ (`pending` = delta sau khi train từ `held`). Server giữ
`server_view[s]` = đúng bản mà s đang giữ (uplink là tất định qua codec), nên
uplink chỉ cần gửi delta `g − server_view[s]` đã nén.

Tại pass (s, trạm) dài d_true (giây):
  1. DOWN: nếu s có pending → scheduler chọn mức theo ctx (dự báo/thật/hoán
     vị); pass thành công khi payload ≤ dung lượng THẬT. Thành công: server
     nhận (sent, base_version), pending = None. Thất bại: pending giữ lại
     (sẽ thử pass sau, hoặc bị thay khi có global mới).
  2. UP: nếu server.version > held_version → delta nén; thành công khi payload
     ≤ dung lượng thật uplink. Thành công: s cập nhật held, rồi train trong quỹ
     đạo → pending mới (thay pending cũ nếu còn — bản cũ đã lỗi thời).
  3. Hai chiều là hai kênh riêng (tần số khác nhau), mỗi chiều dùng trọn d_true.
Bắt đầu: mọi s giữ g0 (phiên bản 0) và đã train một lần trước pass đầu tiên.

Đánh giá: mỗi `eval_every_s` giây mô phỏng, accuracy của g trên test → đường
accuracy-theo-thời-gian; cùng lúc ghi byte luỹ kế → accuracy-theo-byte.

Tiêm nhiễu độ nhạy (Amendment 1): d_true = d_sgp4 + ε, ε ~ N(0, σ), clip ≥ 30 s;
d_pred = d_sgp4 luôn. σ = 0 mặc định (oracle ≡ window_aware margin 0).

Knob ablation của bản journal (Amendment 4; mặc định = hành vi hội nghị):
  ef            both | client | server | none — error feedback ở phía nào
  scheduler_up  scheduler cho chiều UP (global → vệ tinh); mặc định = `scheduler`
  ladder_up     thang cho chiều UP; mặc định = `ladder`
  margin        biên an toàn (float) của window_aware
"""

from __future__ import annotations

import copy
import time

import numpy as np
import pandas as pd
import torch

from src.compress.codec import ErrorFeedback, LEVEL_BY_NAME, payload_bytes
from src.compress.scheduler import PassCtx, build_scheduler
from src.fed.algos import Server
from src.fed.train import evaluate, get_vec, set_seed, set_vec, train_epochs
from src.orbit.linkbudget import Link


EF_MODES = {"both": (True, True), "client": (True, False), "server": (False, True), "none": (False, False)}


class Satellite:
    def __init__(self, name: str, X: torch.Tensor, y: torch.Tensor, g0: torch.Tensor, ef: bool = True):
        self.name = name
        self.X, self.y = X, y
        self.held = g0.clone()
        self.held_version = 0
        self.pending: torch.Tensor | None = None
        self.pending_base = 0
        self.ef = ErrorFeedback(g0.numel(), enabled=ef)
        self.n_trained = 0


def _train_delta(model, sat: Satellite, cfg: dict, seed: int) -> torch.Tensor:
    set_vec(model, sat.held)
    anchor = sat.held.clone() if cfg.get("prox_mu", 0) > 0 else None
    train_epochs(model, sat.X, sat.y, cfg["local_epochs"], cfg, seed,
                 prox_mu=cfg.get("prox_mu", 0.0), prox_anchor=anchor)
    sat.n_trained += 1
    return get_vec(model) - sat.held


def run_simulation(
    passes: pd.DataFrame,
    sats_data: dict[str, tuple[torch.Tensor, torch.Tensor]],
    X_test: torch.Tensor,
    y_test: torch.Tensor,
    model: torch.nn.Module,
    cfg: dict,
    seed: int,
    log: bool = False,
) -> dict:
    """Trả về {"curve": DataFrame, "summary": dict}."""
    set_seed(seed)
    rng = np.random.default_rng(seed)
    t_wall = time.time()

    g0 = get_vec(model)
    n = g0.numel()
    names = list(sats_data)
    ef_client, ef_srv = EF_MODES[cfg.get("ef", "both")]
    sats = {s: Satellite(s, X, y, g0, ef=ef_client) for s, (X, y) in sats_data.items()}
    server = Server(g0, len(names), cfg)
    server_view = {s: g0.clone() for s in names}
    ef_server = {s: ErrorFeedback(n, enabled=ef_srv) for s in names}
    link = Link(cfg["rate_down_bps"], cfg["rate_up_bps"], cfg.get("overhead_s", 10.0))
    ladder = cfg.get("ladder") or "prereg"
    margin = cfg.get("margin") or None
    sched = build_scheduler(cfg["scheduler"], ladder, margin if cfg["scheduler"] == "window_aware" else None)
    up_name = cfg.get("scheduler_up") or cfg["scheduler"]
    sched_up = build_scheduler(up_name, cfg.get("ladder_up") or ladder,
                               (cfg.get("margin_up", margin) or None) if up_name == "window_aware" else None)
    horizon = cfg["days"] * 86400.0

    # Lịch: chỉ pass của vệ tinh có dữ liệu, trong horizon
    ps = passes[passes.sat.isin(names) & (passes.t_rise < horizon)].sort_values("t_rise").reset_index(drop=True)
    d_sgp4 = ps.duration_s.to_numpy(dtype=float)
    sigma = float(cfg.get("duration_noise_s", 0.0))
    d_true = np.maximum(d_sgp4 + rng.normal(0.0, sigma, len(ps)), 30.0) if sigma > 0 else d_sgp4.copy()
    d_perm = d_sgp4[rng.permutation(len(ps))]

    # Mọi vệ tinh train một lần từ g0 trước pass đầu
    for k, s in enumerate(names):
        sats[s].pending = _train_delta(model, sats[s], cfg, seed * 100_003 + k)
        sats[s].pending_base = 0

    stats = dict(pass_total=0, down_try=0, down_ok=0, up_try=0, up_ok=0,
                 bytes_down=0, bytes_up=0, level_hist={}, level_hist_down={}, level_hist_up={})
    curve = []
    next_eval = 0.0
    eval_every = float(cfg["eval_every_s"])

    def _eval(t):
        set_vec(model, server.g)
        m = evaluate(model, X_test, y_test)
        curve.append({"t_s": t, "acc": m["acc"], "macro_f1": m["macro_f1"],
                      "version": server.version, "bytes_down": stats["bytes_down"],
                      "bytes_up": stats["bytes_up"], "bytes_total": stats["bytes_down"] + stats["bytes_up"]})

    for i, row in enumerate(ps.itertuples(index=False)):
        t = float(row.t_rise)
        while next_eval <= t and next_eval <= horizon:
            _eval(next_eval)
            next_eval += eval_every
        s = sats[row.sat]
        stats["pass_total"] += 1
        cap_down_true, cap_up_true = link.capacity_bytes(float(d_true[i]))

        # 1. DOWN
        if s.pending is not None:
            stats["down_try"] += 1
            ctx = PassCtx(float(d_true[i]), float(d_sgp4[i]), float(d_perm[i]), link, "down")
            lv = sched.choose(n, ctx)
            if lv is not None and payload_bytes(lv, n) <= cap_down_true:
                sent = s.ef.compress(s.pending, lv)
                server.receive(sent, s.pending_base, len(s.y))
                stats["down_ok"] += 1
                stats["bytes_down"] += payload_bytes(lv, n)
                stats["level_hist"][lv.name] = stats["level_hist"].get(lv.name, 0) + 1
                stats["level_hist_down"][lv.name] = stats["level_hist_down"].get(lv.name, 0) + 1
                s.pending = None

        # 2. UP
        if server.version > s.held_version:
            stats["up_try"] += 1
            ctx = PassCtx(float(d_true[i]), float(d_sgp4[i]), float(d_perm[i]), link, "up")
            lv = sched_up.choose(n, ctx)
            if lv is not None and payload_bytes(lv, n) <= cap_up_true:
                delta_up = server.g - server_view[row.sat]
                sent = ef_server[row.sat].compress(delta_up, lv)
                server_view[row.sat] += sent
                s.held = server_view[row.sat].clone()
                s.held_version = server.version
                stats["up_ok"] += 1
                stats["bytes_up"] += payload_bytes(lv, n)
                stats["level_hist"][lv.name] = stats["level_hist"].get(lv.name, 0) + 1
                stats["level_hist_up"][lv.name] = stats["level_hist_up"].get(lv.name, 0) + 1
                # 3. train trong quỹ đạo -> pending mới
                s.pending = _train_delta(model, s, cfg, seed * 100_003 + 7919 * (i + 1))
                s.pending_base = s.held_version

    while next_eval <= horizon:
        _eval(next_eval)
        next_eval += eval_every

    curve_df = pd.DataFrame(curve)
    final = curve_df.iloc[-1]
    mid = curve_df.iloc[(curve_df.t_s - 3 * 86400).abs().argmin()]
    summary = {
        "acc_final": float(final.acc), "f1_final": float(final.macro_f1),
        "acc_3d": float(mid.acc),
        "acc_auc_norm": float(getattr(np, "trapezoid", getattr(np, "trapz", None))(curve_df.acc.to_numpy(), curve_df.t_s.to_numpy())
                              / max(float(curve_df.t_s.iloc[-1]), 1.0)),
        "versions": int(server.version),
        "n_params": int(n), "bytes_fp32": int(payload_bytes(LEVEL_BY_NAME["none"], n)),
        "staleness_mean": float(np.mean(server.staleness_log)) if server.staleness_log else float("nan"),
        "dropped_stale": int(server.n_dropped_stale),
        "wall_s": time.time() - t_wall,
        **{k: v for k, v in stats.items() if not k.startswith("level_hist")},
        "level_hist": stats["level_hist"],
        "level_hist_down": stats["level_hist_down"],
        "level_hist_up": stats["level_hist_up"],
    }
    if log:
        print(f"    acc@7d={summary['acc_final']:.4f} acc@3d={summary['acc_3d']:.4f} v={server.version} "
              f"down {stats['down_ok']}/{stats['down_try']} up {stats['up_ok']}/{stats['up_try']} "
              f"bytes {(stats['bytes_down']+stats['bytes_up'])/1e6:.2f} MB  {summary['wall_s']:.1f}s", flush=True)
    return {"curve": curve_df, "summary": summary}
