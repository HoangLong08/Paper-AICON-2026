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

## Bài hội nghị — ĐÃ BỎ (02/12/2026), chỉ làm journal

Người dùng đã bỏ bài hội nghị. Vì vậy `paper/`, `paper-overleaf.zip`, `scripts/build_tables.py`, `scripts/build_figures.py` và `scripts/make_overleaf_zip.py` đã được gỡ khỏi repo.

Bản cuối nằm ở tag git **`conference-final`**: LNCS 17 trang, email thầy Hảo `haodp@dau.edu.vn`. Cần xem lại thì chạy `git checkout conference-final -- paper`.

Hiện chỉ còn **một** sản phẩm là **`journal-overleaf.zip`**, sinh bằng `scripts/build_journal_pack.py`. Zip này thay cho `journal-results-pack.zip` cũ (script tự xoá file cũ).

**Bản thảo journal: `journal/main.tex`** (IEEEtran `[journal]`, thêm `journal/refs.bib`).
- Văn phong và khối tác giả chép từ `conference-final`. Khung bài: "When does knowing the contact window help?".
- Mọi kết quả trong văn xuôi là macro của `journal/tables/paper_macros.tex`, sinh bằng `scripts/paper_macros_journal.py`.
- `\pend{…}` (chữ đỏ) là chỗ chờ wave 5 hoặc wave 6. `\authorsconfirm{…}` (chữ xanh) là ô để thầy điền: CRediT, Funding, COI, AI-use, URL repo.
- Tài liệu mới đều đã kiểm và ghi ở `de-xuat/citations-verified.md`, mục "Bổ sung cho bản journal".


## BẢN JOURNAL — ĐANG CHẠY (cập nhật 30/11/2026)

Yêu cầu: chạy lại thực nghiệm n=16 + ablation A–D, vẽ hình IEEE, gửi thầy (trang báo cáo riêng tư + zip). Kế hoạch đã duyệt, thiết kế khoá ở `docs/preregistration.md` **Amendment 4**.

- **Harness tất định**: `src/determinism.py` (ghim MKL/ATen/oneDNN, 1 thread, mỗi run một process, fingerprint CPU + `curve_sha256`).
  - **Cổng W0 nấc 0**: KHÔNG QUA (Intel Xeon vs AMD EPYC lệch).
  - **Nấc 1** (tắt mkldnn): không đổi gì.
  - **Nấc 2** (`MKL_CBWR=COMPATIBLE,STRICT`): 4/4 notebook Intel trùng sha, đang chờ một máy AMD để kết luận. Nếu Kaggle không cấp AMD, kiểm bằng WSL Ubuntu trên Ryzen local.
- **Plan**: `configs/journal/*.yaml` → `scripts/plan_journal.py` → `configs/journal/_plan.json` (292 cfg, 4.630 job, 19 shard × ~10 h). Kaggle giới hạn **5 phiên CPU đồng thời**.
- **Chạy một shard**: `build_kaggle_script.py --cpu --pip "skyfield==1.55 sgp4==2.27" --entry scripts/run_fl.py --entry-args "--plan configs/journal/_plan.json --shard w1s0" [--env ...] --name j_w1s0`, rồi `push_kaggle.py --name j_w1s0 --kernel hlongg28/p5-features` (nhóm D thêm `--kernel hlongg28/p5-feat-resisc45`).
- **Tải và gộp**: `fetch_kaggle_results.py --raw <slug>` → `merge_journal.py`. Run của cổng thất bại để ở `results/j/gate/`, KHÔNG trộn vào `results/j/runs/`.
- **Phân tích**: `run_stats_journal.py` → `build_tables_journal.py` → `paper_macros_journal.py` → `build_figures_journal.py` → `cd journal && latexmk -pdf main.tex && latexmk -pdf results_book.tex` → `check_paper.py journal/main.tex` → `build_journal_pack.py`. Hình 1 (sơ đồ harness) ở `journal/figures/fig01_harness.*`.
- **Đặc trưng RESISC45**: `p5-feat-resisc45` (sha `4f341a48…`).


### Tiến độ chiến dịch (cập nhật 02/12/2026 17:00)
| Lượt | Notebook | Trạng thái |
|---|---|---|
| W0 | cổng, nấc 2 | xong; canary_ref chốt |
| 1–4 | w1s0–s5, w2s0–s3, m1s0–s9 | **xong, gộp đủ 100 % (4.630 job)**; thống kê/hình/bảng/results book v1 ở commit `8fdac67` |
| 5 | w5s0–s4 (Amendment 5: EF server cộng residual hai lần → độ nhạy `ef=client`/`none`, 672 job) | **xong, gộp lúc 23:54 02/12** (canary identical, 0 lệch, commit `8fdac67`). **A6: cả 5 phán quyết GIỮ**, nhưng R1b-c và R2-c ngược dấu trên AUC (đối chứng hoán vị học nhanh hơn WA). Thăm dò dưới client EF: WA (thang prereg) thua q8 4,4 điểm ở 2,4 kbps. Ở 1,2 kbps và với 1 trạm, lợi thế của WA biến mất, còn top-k cố định là tốt nhất. Đã viết vào VI-B của `journal/main.tex`. |
| 6 | w6s0–s3 (Amendment 7, seed 16–31, `ef=client`, 480 job) | đẩy khoảng 23:54 02/12, **đang RUNNING**. Mỗi shard tối đa khoảng 7,7 h, nên dự kiến xong khoảng 08:00 03/12. Lưu ý: so sánh A7-2 dùng q4, trong khi dưới client EF top-k mạnh hơn ở 1,2 kbps và với 1 trạm. Điều này đã ghi trong bài. |

**Wave 6 (Amendment 7, commit `e45c99a`, 02/12 19:15).**
- Khẳng định trên seed 16–31, `ef=client`. Nhóm G1/G2: 30 cell × 16 seed = 480 job, shard `w6s0..s3` (≤ 7,7 h mỗi shard). Notebook đã build `dirty=False`.
- Script nền `push_w6_when_free.sh` (scratchpad) đẩy `j_w6sN` khi có slot, rồi tải và gộp wave 5.
- **Nếu session đã kết thúc:**
  - kiểm trạng thái: `python -m kaggle kernels status hlongg28/p5-j-w5sN` và `…/p5-j-w6sN`;
  - đẩy tay shard nào chưa có: `python scripts/push_kaggle.py --name j_w6sN --kernel hlongg28/p5-features --kernel hlongg28/p5-feat-resisc45`;
  - **đừng** đẩy lại slug đang RUNNING.
- Phân tích viết sẵn: `confirm_A7` → `tab_A7` (A7-1: R1b-r / R2-r / H5-r, Holm m = 3; A7-2: 4 chế độ × 2 thang so với q4, Holm m = 8).


**Review ARS (02/12 17:40, methodology-focus → major revision).**
- Toàn văn ở `journal/REVIEW_ARS.md`. Đã sửa theo review (mục 10 của `journal/REPORT.md`).
- **Amendment 6** (commit `0195f5b`, trước output wave 5): family hiệu chỉnh R1b-c / R2-c / R2x-c / H5-c / H7-c → GIỮ / HẠ MỨC / RÚT (`tab_A6`).
- Còn mở, chờ người dùng quyết: (a) wave 6 khẳng định trên seed 16–31 dưới `ef=client` + kiểm định bản đồ chế độ; (b) nhân tố lịch pass; (c) QI-KAN n_freq = 1 trong FL.

**Lỗi EF (Amendment 5).** `src/fed/sim.py` bước UP nén `server.g − server_view[sat]` (đã chứa phần chưa gửi) rồi `ErrorFeedback` server cộng residual lần nữa ⇒ top-k phân kỳ (test `test_server_ef_double_counts_residual_amendment5`). Thiết kế đúng = `ef=client`. KHÔNG sửa mặc định `ef=both` (giữ tái lập các run đã có); mọi so sánh hiệu chỉnh nằm ở nhóm F1/F2.

Bài học: hàng đợi đẩy chạy nền (kể cả process tách riêng) CHẾT khi session Claude Code kết thúc ⇒ mỗi lần quay lại phải kiểm trạng thái và đẩy tay. Kiểm trạng thái: `python -m kaggle kernels status hlongg28/p5-j-<shard>`. ĐỪNG đẩy lại slug đang RUNNING (tạo version mới).

## Việc kế tiếp

1. Wave 5 xong (khoảng 01:00 ngày 03/12) → tải và gộp → `tab_A6` → chạy lại khâu phân tích → viết các `\pend` của mục VI-B (A6) trong `journal/main.tex`.
2. Wave 6 xong (khoảng 09:00–10:00 ngày 03/12) → tải và gộp → `tab_A7` → viết VI-B (A7-1), VI-C (A7-2), đóng góp, Discussion, Conclusion và Abstract theo hai nhánh đã định trong plan.
3. Cho tới khi `grep -c '\\pend' journal/main.tex` = 0:
   - rà trích dẫn;
   - review ARS (tối đa 2 vòng);
   - `build_journal_pack.py`;
   - làm trang báo cáo riêng tư cho thầy.

## Quyết định đã chốt (không mở lại nếu không có lý do mới)

- Backbone ResNet18 ImageNet đông lạnh, không fine-tune. Đặc trưng sha256 `b38b933288920a9c5ead6365270eb5e4b2fe4580a81f0834ffaca3f784701132`.
- Lịch pass: TLE Planet snapshot 17/09/2026 (sha LF `fea7c513faa4`), 20 Flock, 4 trạm, ngưỡng 10°, 7 ngày. Kaggle sinh lại trùng khít local.
- Mọi run FL: **1 thread torch/process** (đổi số thread là đổi số).
- Rate quyết định 2,4 kbps; uplink = 1/4 downlink.
- Thang nén preregister giữ cho E2–E5; thang Pareto mở rộng chỉ dùng ở E6 (thăm dò).

## Chuỗi cấm (cổng `check_paper.py`)

"quantum advantage", "quantum speedup", "quantum supremacy", "first", "outperforms SOTA", "state-of-the-art performance", em-dash `—`.
