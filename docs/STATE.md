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

## Bản thảo paper — ĐÃ VIẾT XONG (18/09/2026)

`paper/main.tex` đầy đủ, **đã chuyển sang Springer LNCS (21/09/2026)** theo bản mẫu nhận được (`main.pdf` ở gốc repo): `llncs` [runningheads] + `splncs04`, hiện tên 3 tác giả (Vo Hoang Long Nguyen, Phuc Hao Do — Danang Architecture University; Nang Hung Van Nguyen — University of Science and Technology; nộp double-blind thì đổi `\anonymoustrue`), abstract rút còn 248 từ (giới hạn LNCS 150–250). Build ra **16 trang LNCS** (bản IEEE cũ: 8 trang hai cột), 0 overfull, 0 tham chiếu thiếu, `check_paper.py` **PASS**. `llncs.cls` v2.26 và `splncs04.bst` nằm sẵn trong `paper/`. Khung đã đảo theo phán quyết: **C3 (harness) → C1 (kết quả hỗn hợp có kiểm soát) → C2 (phát hiện âm)**, cộng mục riêng cho "model-fits-window" (E5c) là kết quả mạnh nhất.

- Tiêu đề đổi thành *Window-Aware Compression for Federated Learning over LEO Constellations: An Open Harness and a Preregistered Benchmark*. **Bỏ "Quantum-Inspired" khỏi tiêu đề** cho khớp tiền lệ paper #3 và cho khớp việc C2 là phát hiện âm. Muốn giữ tiêu đề cũ thì sửa `\title` trong `paper/main.tex`.
- Dùng đủ 7 bảng + 4 hình (thêm `fig_e5c` mới).
- 25 tài liệu tham khảo trong `paper/refs.bib`, mỗi cái có dòng VERIFIED/PARTIAL trong `de-xuat/citations-verified.md`.
- Số trong văn xuôi đi qua `paper/tables/macros.tex` (sinh tự động). **Không gõ số trực tiếp vào `main.tex`.**

Build: `cd paper && latexmk -pdf main.tex`. Sinh lại dẫn xuất: `python scripts/build_tables.py && python scripts/build_figures.py`.


## BẢN JOURNAL — ĐANG CHẠY (cập nhật 30/11/2026)

Yêu cầu: chạy lại thực nghiệm n=16 + ablation A–D, vẽ hình IEEE, gửi thầy (trang báo cáo riêng tư + zip). Kế hoạch đã duyệt, thiết kế khoá ở `docs/preregistration.md` **Amendment 4**.

- **Harness tất định**: `src/determinism.py` (ghim MKL/ATen/oneDNN, 1 thread, mỗi run một process, fingerprint CPU + `curve_sha256`).
  - **Cổng W0 nấc 0**: KHÔNG QUA (Intel Xeon vs AMD EPYC lệch).
  - **Nấc 1** (tắt mkldnn): không đổi gì.
  - **Nấc 2** (`MKL_CBWR=COMPATIBLE,STRICT`): 4/4 notebook Intel trùng sha, đang chờ một máy AMD để kết luận. Nếu Kaggle không cấp AMD, kiểm bằng WSL Ubuntu trên Ryzen local.
- **Plan**: `configs/journal/*.yaml` → `scripts/plan_journal.py` → `configs/journal/_plan.json` (292 cfg, 4.630 job, 19 shard × ~10 h). Kaggle giới hạn **5 phiên CPU đồng thời**.
- **Chạy một shard**: `build_kaggle_script.py --cpu --pip "skyfield==1.55 sgp4==2.27" --entry scripts/run_fl.py --entry-args "--plan configs/journal/_plan.json --shard w1s0" [--env ...] --name j_w1s0`, rồi `push_kaggle.py --name j_w1s0 --kernel hlongg28/p5-features` (nhóm D thêm `--kernel hlongg28/p5-feat-resisc45`).
- **Tải và gộp**: `fetch_kaggle_results.py --raw <slug>` → `merge_journal.py`. Run của cổng thất bại để ở `results/j/gate/`, KHÔNG trộn vào `results/j/runs/`.
- **Phân tích**: `run_stats_journal.py` → `build_tables_journal.py` → `build_figures_journal.py` → `cd journal && latexmk -pdf results_book.tex` → `build_journal_pack.py`. Hình 1 (sơ đồ harness) ở `journal/figures/fig01_harness.*`.
- **Đặc trưng RESISC45**: `p5-feat-resisc45` (sha `4f341a48…`).


### Tiến độ chiến dịch (cập nhật 02/12/2026 17:00)
| Lượt | Notebook | Trạng thái |
|---|---|---|
| W0 | cổng, nấc 2 | xong; canary_ref chốt |
| 1–4 | w1s0–s5, w2s0–s3, m1s0–s9 | **xong, gộp đủ 100 % (4.630 job)**; thống kê/hình/bảng/results book v1 ở commit `8fdac67` |
| 5 | w5s0–s4 (Amendment 5: EF server cộng residual hai lần → độ nhạy `ef=client`/`none`, 672 job) | đẩy 16:45 02/12, dự kiến xong ~01:30 03/12. Khi xong: `fetch_kaggle_results.py --raw p5-j-w5sN` ×5 → `merge_journal.py` → thống kê/bảng/hình → điền mục 4 của `journal/REPORT.md` → ARS outline → `build_journal_pack.py` → publish trang báo cáo |

**Wave 6 (Amendment 7, commit `e45c99a`, 02/12 19:15).**
- Khẳng định trên seed 16–31, `ef=client`. Nhóm G1/G2: 30 cell × 16 seed = 480 job, shard `w6s0..s3` (≤ 7,7 h mỗi shard). Notebook đã build `dirty=False`.
- Script nền `push_w6_when_free.sh` (scratchpad) đẩy `j_w6sN` khi có slot, rồi tải và gộp wave 5.
- **Nếu session đã kết thúc:**
  - kiểm trạng thái: `python -m kaggle kernels status hlongg28/p5-j-w5sN` và `…/p5-j-w6sN`;
  - đẩy tay shard nào chưa có: `python scripts/push_kaggle.py --name j_w6sN --kernel hlongg28/p5-features --kernel hlongg28/p5-feat-resisc45`;
  - **đừng** đẩy lại slug đang RUNNING.
- Phân tích viết sẵn: `confirm_A7` → `tab_A7` (A7-1: R1b-r / R2-r / H5-r, Holm m = 3; A7-2: 4 chế độ × 2 thang so với q4, Holm m = 8).

**Bài hội nghị (02/12 19:10, commit `e8a1921`).** Đã công bố lỗi EF server và phạm vi tái lập; sửa `\paramsLinear` 5.130, nhãn `fig_e5c` (số tham số thật, KiB), 8 scheduler phân biệt. Số liệu giữ nguyên. 17 trang LNCS. `paper-overleaf.zip` đóng gói lại từ commit sạch.

**Review ARS (02/12 17:40, methodology-focus → major revision).**
- Toàn văn ở `journal/REVIEW_ARS.md`. Đã sửa theo review (mục 10 của `journal/REPORT.md`).
- **Amendment 6** (commit `0195f5b`, trước output wave 5): family hiệu chỉnh R1b-c / R2-c / R2x-c / H5-c / H7-c → GIỮ / HẠ MỨC / RÚT (`tab_A6`).
- Còn mở, chờ người dùng quyết: (a) wave 6 khẳng định trên seed 16–31 dưới `ef=client` + kiểm định bản đồ chế độ; (b) nhân tố lịch pass; (c) QI-KAN n_freq = 1 trong FL.

**Lỗi EF (Amendment 5).** `src/fed/sim.py` bước UP nén `server.g − server_view[sat]` (đã chứa phần chưa gửi) rồi `ErrorFeedback` server cộng residual lần nữa ⇒ top-k phân kỳ (test `test_server_ef_double_counts_residual_amendment5`). Thiết kế đúng = `ef=client`. KHÔNG sửa mặc định `ef=both` (giữ tái lập các run đã có); mọi so sánh hiệu chỉnh nằm ở nhóm F1/F2.

Bài học: hàng đợi đẩy chạy nền (kể cả process tách riêng) CHẾT khi session Claude Code kết thúc ⇒ mỗi lần quay lại phải kiểm trạng thái và đẩy tay. Kiểm trạng thái: `python -m kaggle kernels status hlongg28/p5-j-<shard>`. ĐỪNG đẩy lại slug đang RUNNING (tạo version mới).

## Việc kế tiếp

1. **Xác nhận giới hạn trang của venue (LNCS).** Bản hiện tại là 16 trang LNCS gồm tài liệu tham khảo; bản mẫu nhận được dài 12 trang. Nếu giới hạn 12 trang: cắt theo thứ tự E6 (§6.6) → E4 (§6.5) → gộp Related Work.
2. Chạy `/ars-reviewer` nội bộ trên `paper/main.pdf` trước khi nộp.
3. Rà lại phần "Reproducibility": trước khi nộp phải thay bằng URL repo thật (hiện chỉ nói "released together", chưa có link).
4. Cân nhắc đọc nguyên văn TR 38.821 nếu reviewer mảng NTN đòi tham số link budget; hiện chỉ trích làm bối cảnh.

## Quyết định đã chốt (không mở lại nếu không có lý do mới)

- Backbone ResNet18 ImageNet đông lạnh, không fine-tune. Đặc trưng sha256 `b38b933288920a9c5ead6365270eb5e4b2fe4580a81f0834ffaca3f784701132`.
- Lịch pass: TLE Planet snapshot 17/09/2026 (sha LF `fea7c513faa4`), 20 Flock, 4 trạm, ngưỡng 10°, 7 ngày. Kaggle sinh lại trùng khít local.
- Mọi run FL: **1 thread torch/process** (đổi số thread là đổi số).
- Rate quyết định 2,4 kbps; uplink = 1/4 downlink.
- Thang nén preregister giữ cho E2–E5; thang Pareto mở rộng chỉ dùng ở E6 (thăm dò).

## Chuỗi cấm (cổng `check_paper.py`)

"quantum advantage", "quantum speedup", "quantum supremacy", "first", "outperforms SOTA", "state-of-the-art performance", em-dash `—`.
