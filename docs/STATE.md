# STATE.md — Mất ngữ cảnh? Đọc file này trước

**Cập nhật: 18/09/2026. Toàn bộ thực nghiệm E0–E6 ĐÃ CHẠY XONG trên Kaggle.**

## Kết quả một dòng

Ràng buộc chặn đúng như đề xuất (byte trên mỗi cửa sổ), **nhưng** lời giải tốt nhất là **thu nhỏ mô hình cho vừa cửa sổ**, không phải lập lịch nén: head tuyến tính 5.130 tham số (20,5 KB < cap uplink 25,6 KiB) đạt 93,7 %, cao hơn mọi scheduler và mọi head lớn hơn.

| Giả thuyết | Phán quyết | Số quyết định |
|---|---|---|
| H1a — C1 > nén cố định tốt nhất | **KHÔNG XÁC NHẬN** | +1,52 điểm acc@7d (p_Holm 0,044) nhưng −5,39 last-24h và −18,11 AUC (p_Holm 0,0002); < 2σ sàn nhiễu 5,60 |
| H1b — C1 > đối chứng hoán vị lịch | **XÁC NHẬN** (cả 3 chỉ số) | +9,67 / +2,72 / +3,29 điểm |
| H2 — QI-KAN không thua MLP | **THẤT BẠI** | 89,4 vs 95,1 (tập trung); 87,3 vs 93,1 (FL) |
| H3 — sàn nhiễu seed | Đo được | std 2,80 điểm ⇒ ngưỡng bôi đậm 5,60 |
| H4 — dấu giữ qua non-IID | Giữ 5/5 mức | nhưng baseline cố định của E4 là mức tệ nhất ⇒ yếu |

Phát hiện phụ có giá trị: top-k sparsification **phân kỳ muộn** (đỉnh 76–82 % rồi sụp ~20 %); lượng tử hoá dày ổn định, 4-bit là mức tốt nhất (88,75 ± 0,31, E6 thăm dò).

## Notebook Kaggle (tất cả private, owner `hlongg28`)

`p5-features` (GPU T4, 14 phút) · `p5-e1-models` · `p5-e2-algos` · `p5-e3-s0..s3` · `p5-e3b-seeds` · `p5-e4-noniid` · `p5-e5-s0/s1` · `p5-e6-ladder`. Tổng GPU dùng: ~14 phút trên hạn mức 30 giờ/tuần. Mọi notebook sinh bởi `scripts/build_kaggle_script.py` (nhúng mã + sha12), đẩy bằng `scripts/push_kaggle.py`, tải về bằng `scripts/fetch_kaggle_results.py`.

## Việc kế tiếp

1. **Viết paper theo khung mới** (`paper/main.tex` còn 7 `[TODO]`): harness mở (C3) thành đóng góp chính; C1 thành kết quả hỗn hợp có kiểm soát; C2 thành phát hiện âm; thêm thông điệp "model-fits-window".
2. Bảng/hình đã sinh sẵn: `paper/tables/tab_{e0,e1,e3,h1,e4,e5c,e6}.tex`, `paper/figures/fig_{e0_pass,e3_time,e3_bytes}.pdf`.
3. Trước khi nộp: `python scripts/check_paper.py` phải PASS (hiện FAIL đúng vì còn TODO).
4. Cần tra thêm: số hiệu 3GPP NTN cho link budget; arXiv 2008.08605 (Schuld et al.) cho phát biểu Fourier; các harness đối sánh (Hypatia, ns3-leo, StarPerf).

## Quyết định đã chốt (không mở lại nếu không có lý do mới)

- Backbone ResNet18 ImageNet đông lạnh, không fine-tune. Đặc trưng sha256 `b38b933288920a9c5ead6365270eb5e4b2fe4580a81f0834ffaca3f784701132`.
- Lịch pass: TLE Planet snapshot 17/09/2026 (sha LF `fea7c513faa4`), 20 Flock, 4 trạm, ngưỡng 10°, 7 ngày. Kaggle sinh lại trùng khít local.
- Mọi run FL: **1 thread torch/process** (đổi số thread là đổi số).
- Rate quyết định 2,4 kbps; uplink = 1/4 downlink.
- Thang nén preregister giữ cho E2–E5; thang Pareto mở rộng chỉ dùng ở E6 (thăm dò).

## Chuỗi cấm (cổng `check_paper.py`)

"quantum advantage", "quantum speedup", "quantum supremacy", "first", "outperforms SOTA", "state-of-the-art performance", em-dash `—`.
