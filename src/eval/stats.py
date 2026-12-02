"""Kiểm định ghép cặp, hiệu chỉnh Holm, effect size, cluster bootstrap.

Copy NGUYÊN từ 4-/src/eval/stats.py (paper #4) — chỉ đổi docstring đầu. Mã tái
dùng được; SỐ của paper #4 thì không (4-/CLAUDE.md:45).

Đơn vị phân tích là **seed** (prereg §0): cùng split, cùng lịch pass, chỉ khác
seed khởi tạo/phân hoạch ⇒ ghép cặp được.

🔴 **Vì sao 8 seed chứ không 5.** Wilcoxon signed-rank hai phía với $n=5$ có
$p_{\\min}=2/2^5=0{,}0625$ — **không bao giờ** đạt $p<0{,}05$, dù hiệu ứng lớn tới
đâu. Với $n=8$, $p_{\\min}=2/2^8=0{,}0078$. Hàm `min_achievable_p` dưới đây tính
đúng đại lượng đó, và `paired_test` **luôn** trả nó về cùng p-value để không ai đọc
"p = 0,0625" như một thất bại của phương pháp thay vì của cỡ mẫu.

🔴 **Cluster bootstrap theo BỆNH NHÂN, không theo ảnh.** A0 cho thấy một bệnh nhân
đóng góp tới **88 ảnh**; lấy mẫu lại theo ảnh coi các frame tương quan cao như độc
lập ⇒ CI hẹp giả tạo.
"""

from __future__ import annotations

import numpy as np
from scipy import stats


def min_achievable_p(n: int) -> float:
    """p hai phía nhỏ nhất mà Wilcoxon signed-rank có thể đạt với n cặp."""
    return float(min(1.0, 2.0 / (2.0**n))) if n > 0 else float("nan")


def rank_biserial(diff: np.ndarray) -> float:
    """Effect size của signed-rank: $(W_+-W_-)/(W_++W_-)$, nằm trong $[-1,1]$."""
    d = np.asarray(diff, dtype=np.float64)
    d = d[d != 0]
    if not len(d):
        return 0.0
    r = stats.rankdata(np.abs(d))
    wp, wn = float(r[d > 0].sum()), float(r[d < 0].sum())
    return (wp - wn) / (wp + wn) if (wp + wn) else 0.0


def cohens_dz(diff: np.ndarray) -> float:
    d = np.asarray(diff, dtype=np.float64)
    sd = d.std(ddof=1) if len(d) > 1 else 0.0
    return float(d.mean() / sd) if sd > 0 else float("nan")


def signed_rank_null_cdf(n: int) -> np.ndarray:
    """CDF chính xác của W+ (không có số 0, không ties) dưới H0, w = 0..n(n+1)/2."""
    M = n * (n + 1) // 2
    c = np.zeros(M + 1, dtype=np.float64)
    c[0] = 1.0
    for r in range(1, n + 1):
        c[r:] = c[r:] + c[:-r].copy()
    return np.cumsum(c) / 2.0 ** n


def hodges_lehmann(d: np.ndarray, alpha: float = 0.05) -> dict:
    """Ước lượng Hodges–Lehmann (median của trung bình Walsh), đúng estimand của Wilcoxon
    signed-rank, kèm CI chính xác từ phân phối null của W+ (bậc thống kê Walsh)."""
    d = np.asarray(d, dtype=np.float64)
    n = len(d)
    if n < 2:
        return {"hl": float("nan"), "hl_lo": float("nan"), "hl_hi": float("nan"), "hl_conf": float("nan")}
    i, j = np.triu_indices(n)
    walsh = np.sort((d[i] + d[j]) / 2.0)
    M = len(walsh)
    cdf = signed_rank_null_cdf(n)
    below = np.nonzero(cdf <= alpha / 2)[0]
    if not len(below):
        return {"hl": float(np.median(walsh)), "hl_lo": float("nan"), "hl_hi": float("nan"), "hl_conf": float("nan")}
    k = int(below[-1]) + 1                       # CI = [A_(k), A_(M-k+1)] (1-based)
    conf = 1.0 - 2.0 * float(cdf[k - 1])
    return {"hl": float(np.median(walsh)), "hl_lo": float(walsh[k - 1]), "hl_hi": float(walsh[M - k]),
            "hl_conf": conf}


def paired_test(a: np.ndarray, b: np.ndarray) -> dict:
    """Wilcoxon signed-rank hai phía cho `a - b`, kèm effect size và cảnh báo cỡ mẫu."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"cap khong khop: {a.shape} vs {b.shape}")
    d = a - b
    n = len(d)
    pmin = min_achievable_p(n)
    if n < 3 or np.allclose(d, 0):
        p, w = float("nan"), float("nan")
    else:
        res = stats.wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
        w, p = float(res.statistic), float(res.pvalue)
    return {
        "n": n, "mean_diff": float(d.mean()),
        "sd_diff": float(d.std(ddof=1)) if n > 1 else float("nan"),
        "wilcoxon_W": w, "p_raw": p,
        "p_min_achievable": pmin,
        # n=5 => pmin=0,0625: mot ket qua "khong y nghia" o day noi ve CO MAU,
        # khong noi ve phuong phap. Ghi thang vao bang de khong ai doc nham.
        "p_floor_blocks_significance": bool(pmin > 0.05),
        "rank_biserial": rank_biserial(d),
        "cohens_dz": cohens_dz(d),
        # Quy ước (báo trong bài): zero_method="wilcox" (bỏ cặp hiệu = 0), method mặc định SciPy
        # (chính xác khi n ≤ 50 và không có ties/số 0, ngược lại xấp xỉ chuẩn).
        "n_zero_diff": int(np.sum(d == 0)),
        "n_tied_abs": int(len(d) - len(np.unique(np.abs(d)))),
        **hodges_lehmann(d),
    }


def holm(pvals: dict[str, float]) -> dict[str, float]:
    """Hiệu chỉnh Holm–Bonferroni trong MỘT family. NaN giữ nguyên NaN."""
    items = [(k, v) for k, v in pvals.items() if v == v]
    m = len(items)
    out = {k: float("nan") for k in pvals}
    run = 0.0
    for i, (k, v) in enumerate(sorted(items, key=lambda kv: kv[1])):
        run = max(run, min(1.0, v * (m - i)))    # đơn điệu không giảm
        out[k] = run
    return out


def friedman(arrays: dict[str, np.ndarray]) -> dict:
    """Omnibus Friedman + Kendall's $W$ trên (seed × phương pháp)."""
    keys = sorted(arrays)
    mat = [np.asarray(arrays[k], dtype=np.float64) for k in keys]
    n, k = len(mat[0]), len(mat)
    if k < 3 or n < 3 or any(len(m) != n for m in mat):
        return {"n": n, "k": k, "chi2": float("nan"), "p": float("nan"),
                "kendall_w": float("nan"), "note": "can >=3 phuong phap va >=3 seed cung co"}
    res = stats.friedmanchisquare(*mat)
    return {"n": n, "k": k, "methods": keys, "chi2": float(res.statistic),
            "p": float(res.pvalue), "kendall_w": float(res.statistic / (n * (k - 1))),
            "note": ""}


def cluster_bootstrap_indices(groups: np.ndarray, n_boot: int, seed: int = 0):
    """Sinh chỉ số hàng bằng cách lấy mẫu lại **nhóm** (bệnh nhân) có hoàn lại."""
    groups = np.asarray(groups)
    uniq, inv = np.unique(groups, return_inverse=True)
    rows_of = [np.flatnonzero(inv == i) for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    for _ in range(n_boot):
        pick = rng.integers(0, len(uniq), size=len(uniq))
        yield np.concatenate([rows_of[i] for i in pick])


def bootstrap_ci(vals: np.ndarray, alpha: float = 0.05) -> tuple[float, float]:
    v = np.asarray(vals, dtype=np.float64)
    v = v[np.isfinite(v)]
    if not len(v):
        return float("nan"), float("nan")
    return (float(np.quantile(v, alpha / 2)), float(np.quantile(v, 1 - alpha / 2)))
