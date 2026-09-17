"""Khớp ngân sách tham số: dạng đóng == đếm thật, sai lệch ≤ 5 % ở mọi ô lưới."""

import yaml

from src.models.budget import match
from src.models.heads import build_head, count_params

CFG = yaml.safe_load(open("configs/e1_models.yaml", encoding="utf-8"))


def test_closed_form_equals_real_count():
    for fam in CFG["families"]:
        for b in CFG["budgets"]:
            m = match(fam, b)
            assert count_params(build_head(fam, 512, 10, m["width"])) == m["params"], (fam, b)


def test_budget_within_5pct():
    for fam in CFG["families"]:
        if fam == "linear":
            continue
        for b in CFG["budgets"]:
            m = match(fam, b)
            assert m["rel_err"] <= 0.05, f"{fam}@{b}: {m['rel_err']*100:.1f}%"
