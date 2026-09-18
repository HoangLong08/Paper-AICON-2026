"""Dung lượng cửa sổ = rate × (duration − overhead). Cố ý đơn giản.

Không mô hình link budget vật lý (EIRP, G/T, Eb/N0). Tốc độ hiệu dụng dành cho
lưu lượng FL là **trục quét** trong config, vì:
  - EO downlink X-band thực tế rất nhanh nhưng bị dữ liệu ảnh chiếm; phần FL
    được chia chỉ là một lát nhỏ, không có con số chuẩn ngành.
  - Uplink S-band/UHF của small-sat thường ở mức kbps.
Số hiệu 3GPP đã tra 18/09/2026 (de-xuat/citations-verified.md): TR 38.811 thuộc
**Release 15**, TR 38.821 thuộc **Release 16** (ghi chú "Rel-17" ở đề xuất gốc là
sai). Nội dung hai TR CHƯA đọc nguyên văn, nên chúng chỉ được trích làm bối cảnh
chuẩn hoá; không con số link budget nào trong code này lấy từ đó.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Link:
    rate_down_bps: float   # vệ tinh -> trạm (update)
    rate_up_bps: float     # trạm -> vệ tinh (global)
    overhead_s: float = 10.0  # acquisition + handshake mỗi pass

    def capacity_bytes(self, duration_s: float) -> tuple[int, int]:
        """(cap_down, cap_up) tính bằng byte cho một pass dài `duration_s`."""
        eff = max(duration_s - self.overhead_s, 0.0)
        return int(self.rate_down_bps * eff / 8), int(self.rate_up_bps * eff / 8)
