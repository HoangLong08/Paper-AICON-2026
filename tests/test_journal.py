"""Bản journal (Amendment 4): knob ablation mới, planner, tất định của run_job."""

import importlib.util
import json
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

from src.compress.codec import LADDERS, ErrorFeedback, encode_decode, payload_bytes, LEVEL_BY_NAME
from src.compress.scheduler import build_scheduler
from src.models.budget import match
from src.models.heads import build_head, count_params

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------------------- codec / scheduler

@pytest.mark.parametrize("ladder", ["dense", "skip_q4", "skip_q8", "prereg", "ext"])
def test_ladders_strictly_decreasing_bytes(ladder):
    # prereg ở n > 65.536 (chỉ số 32 bit): topk20_q8 = q8 về byte — tính chất của thang
    # đã preregister, không sửa; chỉ kiểm prereg ở n ≤ 65.536.
    for n in ((5_130, 20_362) if ladder == "prereg" else (5_130, 20_362, 80_000)):
        b = [payload_bytes(lv, n) for lv in LADDERS[ladder]]
        assert all(x > y for x, y in zip(b, b[1:])), (ladder, b)
        assert LADDERS[ladder][0].name == "none"


def test_dense_ladder_has_no_topk():
    assert all(lv.is_dense for lv in LADDERS["dense"])
    assert [lv.name for lv in LADDERS["skip_q8"]] == ["none", "q8"]


def test_error_feedback_disabled_sends_plain_codec_and_keeps_no_residual():
    torch.manual_seed(0)
    d = torch.randn(1000)
    lv = LEVEL_BY_NAME["topk10_q4"]
    ef = ErrorFeedback(1000, enabled=False)
    sent = ef.compress(d, lv)
    assert torch.equal(sent, encode_decode(d, lv))
    assert torch.count_nonzero(ef.residual) == 0
    ef_on = ErrorFeedback(1000)
    ef_on.compress(d, lv)
    assert torch.count_nonzero(ef_on.residual) > 0


def _uplink_replica_error(level_name: str, server_ef: bool, rounds: int = 40) -> float:
    """Mô phỏng đúng bước UP của sim.py: server nén Δ = g − bản sao đã theo dõi."""
    torch.manual_seed(0)
    n = 20_000
    lv = LEVEL_BY_NAME[level_name]
    g, view, ef = torch.randn(n), torch.zeros(n), ErrorFeedback(n, enabled=server_ef)
    for _ in range(rounds):
        g = g + 0.05 * torch.randn(n)
        view = view + ef.compress(g - view, lv)
    return float((g - view).norm() / g.norm())


def test_server_ef_double_counts_residual_amendment5():
    # Amendment 5: Δ_up = g − view đã chứa phần chưa gửi; EF server cộng residual lần hai.
    # Với top-k bản sao trên vệ tinh phân kỳ; bỏ EF server thì hội tụ. q8 gần như không đổi.
    assert _uplink_replica_error("topk20_q8", server_ef=True) > 10.0
    assert _uplink_replica_error("topk20_q8", server_ef=False) < 0.1
    assert _uplink_replica_error("q8", server_ef=True) < 0.01


def test_extend_adds_only_new_jobs_without_repacking(tmp_path):
    pj = _load("plan_journal")
    base = tmp_path / "cfg"
    base.mkdir()
    (base / "a.yaml").write_text("group: A\nwave: 1\ncells:\n  - product: {arm: [wa, q8]}\nseeds: [0, 1]\n",
                                 encoding="utf-8")
    plan = pj.build(base, workers=4, target_h=9.0)
    old_shards = json.dumps(plan["shards"], sort_keys=True)
    (base / "b.yaml").write_text("group: B\nwave: 5\ncells:\n  - product: {ef: [client], arm: [wa, q8]}\n"
                                 "  - product: {arm: [wa]}\nseeds: [0, 1]\n", encoding="utf-8")
    made = pj.extend(plan, base, ["b.yaml"], workers=4, target_h=9.0)
    assert made and all(s.startswith("w5s") for s in made)
    new_jobs = [r for s in made for r in plan["shards"][s]["jobs"]]
    assert len(new_jobs) == 4 == len(set(new_jobs))           # (wa, q8) × ef=client × 2 seed; "wa" trùng A
    assert json.dumps({k: v for k, v in plan["shards"].items() if k not in made}, sort_keys=True) == old_shards
    assert "B" in plan["groups"] and len(plan["groups"]["B"]["cells"]) == 3


def test_extend_fresh_seeds_reuses_cfg_but_adds_new_jobs_amendment7(tmp_path):
    pj = _load("plan_journal")
    base = tmp_path / "cfg"
    base.mkdir()
    (base / "a.yaml").write_text("group: F\nwave: 5\ncells:\n  - product: {ef: [client], arm: [wa, perm]}\n"
                                 "seeds: [0, 1, 2]\n", encoding="utf-8")
    plan = pj.build(base, workers=4, target_h=9.0)
    old_jobs = set(plan["jobs"])
    (base / "g.yaml").write_text("group: G\nwave: 6\ncells:\n  - product: {ef: [client], arm: [wa, perm]}\n"
                                 "seeds: [16, 17, 18]\n", encoding="utf-8")
    made = pj.extend(plan, base, ["g.yaml"], workers=4, target_h=9.0)
    new = {r for s in made for r in plan["shards"][s]["jobs"]}
    assert made and all(s.startswith("w6s") for s in made)
    assert len(new) == 6 and not (new & old_jobs)
    assert {int(r.rsplit("_s", 1)[1]) for r in new} == {16, 17, 18}
    # cùng cfg_hash với nhóm F (chỉ khác seed)
    assert {c["cfg_hash"] for c in plan["groups"]["G"]["cells"]} == {c["cfg_hash"] for c in plan["groups"]["F"]["cells"]}


def test_cells_pair_does_not_pool_seeds_across_waves():
    rs = _load("run_stats_journal")
    rows = [{"cfg_hash": h, "seed": s, "acc_final": (0.9 if h == "a" else 0.5) + (0.3 if s >= 16 else 0.0) + 0.001 * s}
            for h in ("a", "b") for s in range(32)]
    C = rs.Cells(pd.DataFrame(rows))
    t_old = C.pair("a", "b", "acc_final", list(range(16)))
    t_new = C.pair("a", "b", "acc_final", list(range(16, 32)))
    assert t_old["n"] == 16 and t_new["n"] == 16
    assert set(t_old["seeds"]) == set(range(16)) and set(t_new["seeds"]) == set(range(16, 32))
    assert len(C.series("a", "acc_final", list(range(16)))) == 16


def test_margin_float_equals_suffix():
    a, b = build_scheduler("window_aware", "prereg", 0.1), build_scheduler("window_aware_m10")
    assert a.margin == b.margin == 0.1 and a.name == b.name
    with pytest.raises(ValueError):
        build_scheduler("window_aware_m10", "prereg", 0.2)
    with pytest.raises(ValueError):
        build_scheduler("window_aware", "nope")


# ----------------------------------------------------------------------------- sim knobs

from tests.test_sim import _run  # noqa: E402


def test_defaults_are_backward_compatible():
    a = _run("window_aware")["curve"]
    b = _run("window_aware", ef="both", scheduler_up="window_aware", ladder="prereg", margin=0.0,
             staleness_weight="sqrt")["curve"]
    assert a.equals(b)


@pytest.mark.parametrize("kw", [dict(ef="none"), dict(ef="client"), dict(ef="server"),
                                dict(scheduler_up="fixed_q8"), dict(staleness_weight="none"),
                                dict(ladder="dense"), dict(ladder="skip_q8")])
def test_knobs_run_and_report_direction_hist(kw):
    s = _run("window_aware", **kw)["summary"]
    assert s["down_ok"] + s["up_ok"] > 0
    assert sum(s["level_hist_down"].values()) == s["down_ok"]
    assert sum(s["level_hist_up"].values()) == s["up_ok"]
    if kw.get("scheduler_up") == "fixed_q8":
        assert set(s["level_hist_up"]) <= {"q8"}
    if kw.get("ladder") == "skip_q8":
        assert set(s["level_hist"]) <= {"none", "q8"}


def test_ef_off_changes_topk_trajectory():
    a = _run("fixed_topk10_q4")["curve"]
    b = _run("fixed_topk10_q4", ef="none")["curve"]
    assert not a.acc.equals(b.acc)


def test_head_45_classes_param_formula():
    for fam, budget in (("linear", 25000), ("mlp", 25000), ("kan", 25000), ("qikan", 25000)):
        m = match(fam, budget, n_classes=45)
        net = build_head(fam, 512, 45, m["width"])
        assert count_params(net) == m["params"]
    assert match("linear", 25000, n_classes=45)["params"] == 512 * 45 + 45


# ----------------------------------------------------------------------------- planner

PJ = _load("plan_journal")


def test_canonical_hash_ignores_irrelevant_keys():
    h = lambda **kw: PJ.cfg_hash(PJ.resolve({}, kw))  # noqa: E731
    assert h(arm="q8") == h(scheduler="fixed_q8", ladder="ext")          # thang vô nghĩa với mức cố định
    assert h(arm="q8") == h(arm="q8", margin=0.2)                       # margin chỉ cho window_aware
    assert h(arm="wa") != h(arm="wa_ext")
    assert h(arm="wa") == h(arm="wa", scheduler_up="window_aware", ladder_up="prereg")
    assert h(arm="wa", algo="fedavg") == h(arm="wa", algo="fedavg", buffer_k=8)
    assert h(family="linear", arm="none") == h(family="linear", arm="none", budget=80000)
    assert h(arm="wa", alpha="inf") == h(arm="wa", alpha="iid")
    with pytest.raises(SystemExit):
        PJ.resolve({}, {"bogus": 1})


def test_plan_dedupes_and_packs_every_job_once(tmp_path):
    (tmp_path / "a.yaml").write_text(
        "group: GA\nwave: 1\nseeds: [0, 1]\ncells:\n"
        "  - product: {arm: [wa, q8], rate_down_bps: [1200, 2400]}\n", encoding="utf-8")
    (tmp_path / "b.yaml").write_text(
        "group: GB\nwave: 2\nseeds: [0, 1, 2]\ncells:\n"
        "  - {tag: wa, arm: wa}\n  - {tag: q8x, scheduler: fixed_q8, ladder: ext}\n"
        "  - {tag: k8, arm: wa, buffer_k: 8}\n", encoding="utf-8")
    plan = PJ.build(tmp_path, workers=4, target_h=0.5)
    # GA: 4 cell × 2 seed; GB: wa và q8x trùng GA ở seed 0,1 (+ seed 2 mới), k8 mới
    ga = {f"{c['cfg_hash']}_s{s}" for c in plan["groups"]["GA"]["cells"] for s in c["seeds"]}
    assert len(ga) == 8
    assert plan["jobs"][f"{PJ.cfg_hash(PJ.resolve({}, {'arm': 'wa'}))}_s0"]["wave"] == 1
    assert plan["jobs"][f"{PJ.cfg_hash(PJ.resolve({}, {'arm': 'wa'}))}_s2"]["wave"] == 2
    assigned = [r for s, d in plan["shards"].items() if not s.startswith("w0") for r in d["jobs"]]
    non_canary = [r for r in plan["jobs"] if r not in plan["canary"]]
    assert sorted(assigned) == sorted(non_canary)
    assert len(plan["jobs"]) == 8 + 2 + 3 + len(plan["canary"])


def test_real_journal_plan_builds_without_duplicate_tags():
    plan = PJ.build(ROOT / "configs" / "journal", workers=4, target_h=10.0)
    assert len(plan["canary"]) == 2
    for s, d in plan["shards"].items():
        assert d["est_makespan_h"] <= 10.0 + 1e-6, s
    assert {"E3", "A1", "B2", "D", "W0"} <= set(plan["groups"])


# ----------------------------------------------------------------------------- tất định của run_job

def _job(tmp_path, scheduler, seed):
    rng = np.random.default_rng(0)
    rows, t = [], 0.0
    for k in range(40):
        t += rng.uniform(600, 1800)
        d = rng.uniform(60, 420)
        rows.append({"sat": f"S{k % 4}", "gs": "g", "t_rise": t, "t_set": t + d, "duration_s": d, "max_elev_deg": 40})
    p = tmp_path / "passes.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    run = {**PJ.DEFAULTS_FL, "features": None, "passes": str(p), "n_clients": 4, "days": 0.4, "family": "mlp",
           "budget": 4000, "scheduler": scheduler, "local_epochs": 1}
    (tmp_path / "curves").mkdir(exist_ok=True)
    return {"rid": f"{scheduler}_s{seed}", "tag": scheduler, "seed": seed, "cfg_hash": "x", "run": run,
            "out": str(tmp_path), "synthetic": 600}


def _child(jobs):
    rf = _load("run_fl")
    return [rf.run_job(j)["curve_sha256"] for j in jobs]


def test_run_job_same_sha_alone_or_after_other_job(tmp_path):
    a, b = _job(tmp_path, "window_aware", 1), _job(tmp_path, "fixed_topk5_q4", 0)
    ctx = mp.get_context("spawn")
    with ctx.Pool(1, maxtasksperchild=1) as pool:
        alone = pool.apply(_child, ([a],))[0]
    with ctx.Pool(1, maxtasksperchild=1) as pool:
        after = pool.apply(_child, ([b, a],))[1]
    assert alone == after
    row = json.loads((tmp_path / "curves" / "window_aware_s1.json").read_text(encoding="utf-8"))
    assert row["fp_env_MKL_CBWR"] == "COMPATIBLE,STRICT" and row["curve_sha256"] == alone


def _mini_plan(tmp_path, ref_sha):
    job = _job(tmp_path, "window_aware", 1)
    run = dict(job["run"], orbit_config="configs/e0_orbit.yaml")
    plan = {"out": str(tmp_path / "out"), "canary": ["c_s1"], "canary_ref": {"c_s1": ref_sha},
            "cfgs": {"c": run}, "jobs": {"c_s1": {"rid": "c_s1", "cfg_hash": "c", "seed": 1, "tags": ["canary"],
                                                    "est_s": 10.0},
                                         "x_s0": {"rid": "x_s0", "cfg_hash": "c", "seed": 0, "tags": ["x"], "est_s": 10.0}},
            "shards": {"t0": {"jobs": ["x_s0"]}}}
    p = tmp_path / "plan.json"
    p.write_text(json.dumps(plan), encoding="utf-8")
    return p


@pytest.mark.parametrize("match", [True, False])
def test_canary_reference_gate(tmp_path, match):
    import subprocess
    import sys
    # sha thật của canary: chạy một lần để lấy
    ctx = mp.get_context("spawn")
    with ctx.Pool(1, maxtasksperchild=1) as pool:
        sha = pool.apply(_child, ([_job(tmp_path, "window_aware", 1)],))[0]
    p = _mini_plan(tmp_path, sha if match else "0" * 64)
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "scripts" / "run_fl.py"), "--plan", str(p),
                        "--shard", "t0", "--synthetic", "600", "--workers", "1", "--out", str(out)],
                       cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if match:
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        assert (out / "curves" / "x_s0.json").exists() and (out / "metrics_t0.csv").exists()
    else:
        assert r.returncode == 3, r.stdout[-2000:] + r.stderr[-2000:]
        assert (out / "CANARY_MISMATCH_t0.json").exists()
        assert not list((out / "curves").glob("*.json"))
