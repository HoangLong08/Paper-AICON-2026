"""Họ head huấn luyện liên bang trên đặc trưng 512-d đông lạnh.

Bốn họ, cùng giao diện `build_head(family, in_dim, n_classes, width, **kw)`:

  linear  : 512 -> 10                                    (tham chiếu, không khớp ngân sách)
  mlp     : 512 -> h -> 10, ReLU                          (1 tham số / cạnh)
  kan     : KAN B-spline (Liu et al. 2024, arXiv 2404.19756), lớp hoá theo
            efficient-kan: mỗi cạnh = w_b·SiLU(x) + Σ_j c_j B_j(x), grid G=5,
            bậc k=3 => G+k = 8 hệ số spline + 1 base = 9 tham số / cạnh
  qikan   : KAN với hàm cạnh quantum-inspired DẠNG ĐÓNG:
                φ(x) = Σ_{k=1..K} [ a_k cos(ω_k x) + b_k sin(ω_k x) ]
            với ω_k HỌC ĐƯỢC. Đây là kỳ vọng ⟨Z⟩ của mạch một qubit data
            re-uploading RY(ω_k x)·RZ(θ): Schuld, Sweke, Meyer, Phys. Rev. A
            103, 032430 (2021), arXiv 2008.08605 (VERIFIED 18/09/2026) cho
            "one can naturally write a quantum model as a partial Fourier
            series in the data" — tức "a unitary-structured edge
            parameterisation, mathematically a learnable-frequency Fourier
            feature map, simulated in closed form on classical hardware".
            ω chia sẻ theo đầu vào (xem QIKANLinear). K=3 => 2K = 6 tham số /
            cạnh + K tần số / đầu vào. KAN cơ sở Fourier ĐÃ CÓ TRƯỚC (repo
            GistNoesis/FourierKAN, không paper; dùng trong FourierKAN-GCF,
            arXiv 2406.01034, CIKM 2025 short, VERIFIED); khác ở ω học được
            và ở mô phỏng dạng đóng.

Mọi họ nhận đầu vào qua `F.layer_norm` KHÔNG tham số (chuẩn hoá theo mẫu) để
không cần thống kê toàn cục — tránh rò thống kê giữa client (ngữ nghĩa FL).

KHÔNG có Qiskit/PennyLane. Không có phát biểu ưu thế lượng tử nào trong code này.
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


def _ln(x: torch.Tensor) -> torch.Tensor:
    return F.layer_norm(x, x.shape[-1:])


class Linear(nn.Module):
    def __init__(self, in_dim: int, n_classes: int, **_):
        super().__init__()
        self.fc = nn.Linear(in_dim, n_classes)

    def forward(self, x):
        return self.fc(_ln(x))


class MLP(nn.Module):
    def __init__(self, in_dim: int, n_classes: int, width: int, **_):
        super().__init__()
        self.fc1 = nn.Linear(in_dim, width)
        self.fc2 = nn.Linear(width, n_classes)

    def forward(self, x):
        return self.fc2(F.relu(self.fc1(_ln(x))))


# ---------------------------------------------------------------- KAN B-spline


class KANLinear(nn.Module):
    """Một lớp KAN: out_j = Σ_i [ w_b[j,i]·SiLU(x_i) + Σ_m c[j,i,m]·B_m(x_i) ].

    Grid đều trên [grid_lo, grid_hi] mở rộng k bậc; hệ số spline khởi tạo nhỏ.
    Tham số: out·in·(G+k) (spline) + out·in (base) = out·in·(G+k+1).
    """

    def __init__(self, in_dim: int, out_dim: int, grid_size: int = 5, spline_order: int = 3,
                 grid_range: tuple[float, float] = (-3.0, 3.0)):
        super().__init__()
        self.in_dim, self.out_dim = in_dim, out_dim
        self.G, self.k = grid_size, spline_order
        h = (grid_range[1] - grid_range[0]) / grid_size
        grid = torch.arange(-spline_order, grid_size + spline_order + 1, dtype=torch.float32) * h + grid_range[0]
        self.register_buffer("grid", grid)  # [G + 2k + 1]
        self.base_weight = nn.Parameter(torch.empty(out_dim, in_dim))
        self.spline_weight = nn.Parameter(torch.empty(out_dim, in_dim, grid_size + spline_order))
        nn.init.kaiming_uniform_(self.base_weight, a=math.sqrt(5))
        nn.init.normal_(self.spline_weight, std=0.1 / math.sqrt(in_dim))

    def b_splines(self, x: torch.Tensor) -> torch.Tensor:
        """Cox–de Boor. x: [B, in] -> [B, in, G+k]."""
        g = self.grid
        x = x.unsqueeze(-1)
        bases = ((x >= g[:-1]) & (x < g[1:])).to(x.dtype)
        for p in range(1, self.k + 1):
            left = (x - g[: -(p + 1)]) / (g[p:-1] - g[: -(p + 1)]) * bases[:, :, :-1]
            right = (g[p + 1:] - x) / (g[p + 1:] - g[1:-p]) * bases[:, :, 1:]
            bases = left + right
        return bases

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        base = F.linear(F.silu(x), self.base_weight)
        spl = F.linear(self.b_splines(x).reshape(x.shape[0], -1),
                       self.spline_weight.reshape(self.out_dim, -1))
        return base + spl


class KAN(nn.Module):
    def __init__(self, in_dim: int, n_classes: int, width: int, grid_size: int = 5, spline_order: int = 3, **_):
        super().__init__()
        self.l1 = KANLinear(in_dim, width, grid_size, spline_order)
        self.l2 = KANLinear(width, n_classes, grid_size, spline_order)

    def forward(self, x):
        return self.l2(_ln(self.l1(_ln(x))))


# ------------------------------------------------------------ QI-KAN (Fourier)


class QIKANLinear(nn.Module):
    """out_j = Σ_i Σ_k [ a[j,i,k] cos(ω[i,k] x_i) + b[j,i,k] sin(ω[i,k] x_i) ].

    Tần số ω[i,k] học được, **chia sẻ theo đầu vào i** (không theo cạnh):
    mỗi đặc trưng x_i được "mã hoá" một lần vào qubit i bằng K lớp RY(ω_k x_i),
    rồi mọi đầu ra j đọc qubit đó bằng hệ số (a, b) riêng — đúng cấu trúc
    "encoding cố định theo dữ liệu, readout huấn luyện được" của Schuld et al.
    2021, và cho phép tính bằng MỘT matmul: [B, in·2K] @ [in·2K, out].

    ω khởi tạo k·π/3 (chu kỳ 6 trên miền chuẩn hoá [-3,3]). Tham số:
    2K·in·out (a, b) + K·in (ω). Mô phỏng dạng đóng, không simulator lượng tử.
    """

    def __init__(self, in_dim: int, out_dim: int, n_freq: int = 3):
        super().__init__()
        self.in_dim, self.out_dim, self.K = in_dim, out_dim, n_freq
        w0 = torch.arange(1, n_freq + 1, dtype=torch.float32) * (math.pi / 3)
        self.omega = nn.Parameter(w0.view(1, -1).repeat(in_dim, 1))          # [in, K]
        self.weight = nn.Parameter(torch.empty(out_dim, in_dim * 2 * n_freq))  # (a, b) xếp phẳng
        self.bias = nn.Parameter(torch.zeros(out_dim))                          # thành phần tần số 0
        nn.init.normal_(self.weight, std=1.0 / math.sqrt(in_dim * 2 * n_freq))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        arg = x[:, :, None] * self.omega[None]                    # [B, in, K]
        feats = torch.cat([torch.cos(arg), torch.sin(arg)], dim=-1)  # [B, in, 2K]
        return F.linear(feats.reshape(x.shape[0], -1), self.weight, self.bias)


class QIKAN(nn.Module):
    def __init__(self, in_dim: int, n_classes: int, width: int, n_freq: int = 3, **_):
        super().__init__()
        self.l1 = QIKANLinear(in_dim, width, n_freq)
        self.l2 = QIKANLinear(width, n_classes, n_freq)

    def forward(self, x):
        return self.l2(_ln(self.l1(_ln(x))))


# ---------------------------------------------------------------------- factory

FAMILIES = {
    "linear": Linear,
    "mlp": MLP,
    "kan": KAN,
    "qikan": QIKAN,
}


def build_head(family: str, in_dim: int, n_classes: int, width: int = 0, **kw) -> nn.Module:
    if family not in FAMILIES:
        raise ValueError(f"family {family!r} không có. Có: {sorted(FAMILIES)}")
    return FAMILIES[family](in_dim=in_dim, n_classes=n_classes, width=width, **kw)


def count_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def params_for_width(family: str, in_dim: int, n_classes: int, width: int, **kw) -> int:
    """Dạng đóng, để `budget.match` không phải dựng model mỗi lần thử."""
    if family == "linear":
        return in_dim * n_classes + n_classes
    if family == "mlp":
        return in_dim * width + width + width * n_classes + n_classes
    if family == "kan":
        per_edge = kw.get("grid_size", 5) + kw.get("spline_order", 3) + 1
        return per_edge * (in_dim * width + width * n_classes)
    if family == "qikan":
        K = kw.get("n_freq", 3)
        return 2 * K * (in_dim * width + width * n_classes) + K * (in_dim + width) + width + n_classes
    raise ValueError(family)
