"""E1 — Họ mô hình ở ngân sách tham số khớp nhau (tập trung, trên cache).

    python scripts/run_models.py --config configs/e1_models.yaml [--synthetic 3000] [--smoke]

Sinh results/e1_models/metrics.csv: một dòng / (family, budget, seed) với
acc/f1 test tại epoch val tốt nhất, params, bytes_fp32, giây CPU / epoch.
"""

from __future__ import annotations

import argparse
import copy
import sys
import time
from pathlib import Path

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.loader import load_features, split_tensors  # noqa: E402
from src.fed.train import evaluate, set_seed, train_epochs  # noqa: E402
from src.manifest import load_config, sha256_file, write_manifest  # noqa: E402
from src.models.budget import fp32_bytes, match  # noqa: E402
from src.models.heads import build_head, count_params  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/e1_models.yaml")
    ap.add_argument("--out", default=None)
    ap.add_argument("--synthetic", type=int, default=0)
    ap.add_argument("--smoke", action="store_true", help="1 seed, 2 epoch")
    args = ap.parse_args()
    cfg = load_config(ROOT / args.config)
    out = Path(args.out) if args.out else ROOT / "results" / cfg["experiment"]
    out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(max(1, torch.get_num_threads()))

    feat = load_features(ROOT / cfg["features"], args.synthetic)
    T = split_tensors(feat)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = T["train"], T["val"], T["test"]
    seeds = cfg["seeds"][:1] if args.smoke else cfg["seeds"]
    epochs = 2 if args.smoke else cfg["epochs"]
    print(f"[data] train {len(Xtr)} val {len(Xva)} test {len(Xte)} synthetic={feat['synthetic']}")

    rows = []
    for fam in cfg["families"]:
        for budget in cfg["budgets"]:
            m = match(fam, budget, n_classes=int(feat["y"].max()) + 1)
            for seed in seeds:
                set_seed(seed)
                net = build_head(fam, 512, int(feat["y"].max()) + 1, m["width"])
                n = count_params(net)
                best, best_state, t_ep = (-1.0, -1), None, []
                for ep in range(epochs):
                    t0 = time.time()
                    train_epochs(net, Xtr, ytr, 1, cfg, seed * 1000 + ep)
                    t_ep.append(time.time() - t0)
                    va = evaluate(net, Xva, yva)
                    if va["acc"] > best[0]:
                        best, best_state = (va["acc"], ep), copy.deepcopy(net.state_dict())
                net.load_state_dict(best_state)
                te = evaluate(net, Xte, yte)
                row = {"family": fam, "budget": budget, "width": m["width"], "params": n,
                       "bytes_fp32": fp32_bytes(n), "seed": seed, "best_epoch": best[1],
                       "val_acc": best[0], "test_acc": te["acc"], "test_f1": te["macro_f1"],
                       "sec_per_epoch": sum(t_ep) / len(t_ep), "synthetic": feat["synthetic"]}
                rows.append(row)
                print(f"[e1 ] {fam:6s} {budget:6d} w={m['width']:4d} p={n:6d} seed={seed} "
                      f"val={best[0]:.4f}@{best[1]:02d} test={te['acc']:.4f} f1={te['macro_f1']:.4f} "
                      f"{row['sec_per_epoch']:.2f}s/ep", flush=True)
            if fam == "linear":
                break  # linear không có width -> chỉ một dòng / seed
    df = pd.DataFrame(rows)
    df.to_csv(out / "metrics.csv", index=False)
    write_manifest(out, cfg["experiment"], cfg, extra={
        "synthetic": feat["synthetic"], "smoke": args.smoke,
        "features_sha256": sha256_file(feat["path"]) if feat["path"] else None,
        "n_rows": len(df), "outputs": ["metrics.csv"],
    })
    print(df.groupby(["family", "budget"]).test_acc.agg(["mean", "std"]).round(4))


if __name__ == "__main__":
    main()
