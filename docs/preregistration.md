# Preregistration — Paper #5: Window-Aware Quantum-Inspired FL over LEO

> **Append-only.** Viết ngày **17/09/2026**, TRƯỚC khi chạy bất kỳ thí nghiệm nào có số.
> Đổi giả thuyết sau khi thấy số = HARKing. Cần đổi → thêm "Amendment n, ngày, lý do", giữ nguyên bản cũ.
> Kỷ luật kế thừa nguyên văn từ `../4-Conference-DAU/CLAUDE.md` §2, §3, §5, §9.

## 0. Bài toán và ràng buộc mô phỏng

- **Task:** phân loại 10 lớp EuroSAT (RGB, 27.000 ảnh, Helber et al.) trong FL trên chòm LEO có liên kết gián đoạn.
- **Client model:** head huấn luyện được trên đặc trưng 512-d của ResNet18 ImageNet **đông lạnh** (không fine-tune trên EuroSAT — tránh rò tín hiệu tập trung vào nhánh FL). Trọng số truyền = trọng số head.
- **Hình học:** SGP4 từ TLE thật (chòm Planet, snapshot CelesTrak, sha256 ghi trong `data/tle/`), ngưỡng cao độ 10°, 4 trạm mặt đất, 7 ngày mô phỏng. **Không mô hình fading, nhiễu, beam scheduling** — khai báo trong Limitations.
- **Link:** uplink và downlink là hai kênh riêng, dung lượng cửa sổ = rate × (duration − overhead). Rate là **trục quét** ∈ {9,6; 56; 256; 1024} kbps downlink (uplink = 9,6 kbps cố định). Số 3GPP NTN `[CẦN VERIFY]`.
- **Đơn vị phân tích thống kê:** seed (ghép cặp). Wilcoxon signed-rank hai phía + Holm trong mỗi family; effect size rank-biserial; bootstrap CI. Với n=5, p_min = 0,0625 → cặp quyết định dùng **8 seed** (p_min = 0,0078).

## 1. Giả thuyết và ngưỡng

### H1 — C1, bộ lập lịch nén nhận biết cửa sổ (đóng góp chính)

- **Phát biểu:** Với cùng mô hình, cùng thuật toán FL, cùng lịch pass, `window_aware` đạt accuracy test cao hơn mọi mức nén cố định `fixed_*` và `none_drop` tại **cùng thời điểm mô phỏng** (t = 3 ngày và t = 7 ngày), trong vùng tốc độ mà payload không nén **không** lọt qua cửa sổ median.
- **Metric quyết định:** accuracy test của global model tại t = 7 ngày mô phỏng (primary); AUC của đường accuracy-theo-thời-gian (co-primary); accuracy theo byte luỹ kế (secondary).
- **Cấu hình quyết định:** FedBuff (K=4), QI-KAN 20k tham số, Dirichlet α=0,5, downlink 56 kbps, uplink 9,6 kbps, 8 seed.
- **Ngưỡng thành công:** (a) `window_aware − best_fixed` > 0 với p_Holm < 0,05 và rank-biserial > 0,5; **và** (b) `window_aware − permuted` > 0 với p_Holm < 0,05. (b) là **cổng sống/chết**: nếu hoán vị lịch mà vẫn "thắng" thì cơ chế dự báo cửa sổ vô nghĩa.
- **Cận trên:** `oracle` (dùng duration thật). Khoảng cách `oracle − window_aware` báo cáo là chi phí sai số dự báo SGP4.
- **Fallback nếu thất bại:** không cứu claim. Paper reframe thành "harness mở + benchmark nén trên lịch LEO thật" (nhóm D của CFP), C1 thành phát hiện âm có kiểm định.

### H2 — C2, tham số hoá quantum-inspired (đóng góp phụ)

- **Phát biểu:** Ở ngân sách tham số thấp (5k), QI-KAN (hàm cạnh Fourier tần số học được, dạng đóng) đạt accuracy tập trung không thấp hơn MLP và KAN B-spline cùng ngân sách (chênh ≤ 5 %, sai lệch cho phép do `budget.match`).
- **Metric quyết định:** accuracy test tập trung (E1), 5 seed, 3 ngân sách {5k, 20k, 80k}.
- **Ngưỡng:** QI-KAN ≥ MLP − 0,5 điểm % tại 5k (non-inferiority). Nếu QI-KAN > MLP với p_Holm < 0,05 thì mới được viết "cao hơn"; nếu không, viết "tương đương".
- **Cấm:** mọi phát biểu về ưu thế lượng tử. Cổng `scripts/check_paper.py` chặn chuỗi.
- **Fallback:** nếu QI-KAN thua MLP > 0,5 điểm % ở mọi ngân sách → C2 thành phát hiện âm trung thực: "mật độ tham số của head không đến từ tham số hoá QI; C1 độc lập với lựa chọn head" (E5c kiểm điều này).

### H3 — Sàn nhiễu seed (control)

- **Phát biểu:** khoảng min–max qua 8 seed của cấu hình mặc định là thước đo mà mọi chênh lệch giữa phương pháp phải vượt qua để được bôi đậm.
- **Quy tắc:** chỉ bôi đậm ô nào có |Δ| > 2·std_seed **và** p_Holm < 0,05. `build_tables.py` thực thi máy móc.

### H4 — Non-IID (E4)

- **Phát biểu:** lợi thế của `window_aware` (H1) giữ dấu qua Dirichlet α ∈ {0,1; 0,5; 1,0; IID}. Không đặt ngưỡng độ lớn; chỉ yêu cầu dấu không đổi ở ≥ 3/4 mức.
- **Geo-track:** chỉ chạy nếu E0b đọc được toạ độ từ GeoTIFF. Không đọc được → ghi Limitations, không thay thế bằng proxy tự chế.

## 2. Những gì KHÔNG được làm

1. Không chọn cấu hình quyết định sau khi thấy số (đã chốt ở H1).
2. Không thêm mức nén mới sau khi thấy `window_aware` thua.
3. Không đổi ngưỡng cao độ / trạm mặt đất / rate để làm C1 "có ý nghĩa" — quét rate là trục báo cáo, không phải nút chỉnh.
4. Không dùng số của hướng PTB-XL (paper #4) dưới bất kỳ dạng nào.
5. Không fine-tune backbone. Nếu accuracy ceiling tập trung < 85 % thì ghi nhận, không đổi backbone giữa chừng (đổi = Amendment).

## 3. Kế hoạch phân tích cố định

- E1: bảng accuracy × ngân sách × họ mô hình, mean ± std (5 seed), kèm bytes fp32.
- E2: bảng accuracy@7d cho 3 thuật toán × {none_drop, window_aware}.
- E3: hình accuracy-theo-thời-gian và -theo-byte, 4 rate; bảng Wilcoxon+Holm family "window_aware vs {oracle, permuted, none_drop, fixed_*}".
- E4: bảng Δ(window_aware − best_fixed) theo α.
- E5: (a) trong E3; (b) bảng sàn nhiễu; (c) bảng head × window_aware trong FL.
- Mọi bảng sinh từ `results/` qua `scripts/build_tables.py`; mỗi bảng có dòng provenance trong `docs/RESULTS.md`.

---

## Amendment 1 — 17/09/2026, sau E0 (hình học, chưa có số accuracy nào)

**Lý do.** `results/e0_orbit/capacity_table.csv` (chòm Planet, 20 Flock, 4 trạm, ngưỡng 10°): pass median 360 s; ở 9,6 kbps dung lượng median đã là 410 KiB/pass, p10 = 207 KiB. Head 20k tham số fp32 = 80 KB, 80k = 320 KB. Với lưới rate gốc {9,6; 56; 256; 1024} kbps, payload không nén **luôn lọt** cửa sổ → H1 không thể kiểm được ở bất kỳ ô nào (điều kiện "payload không nén không lọt cửa sổ median" của H1 không xảy ra). Đây là lỗi ước lượng trước khi có hình học, không phải phản ứng với kết quả hiệu năng.

**Thay đổi (chỉ tham số hình học/liên kết, không đổi giả thuyết, metric, ngưỡng):**
1. Lưới `rate_down` ∈ {1,2; 2,4; 9,6; 38,4} kbps; `rate_up = rate_down / 4` (uplink S-band/UHF chậm hơn downlink; tỉ số cố định 1:4 là giả định, ghi Limitations). Lưới này trải tỉ số payload/dung lượng từ ≈0,2 (không bị chặn — vùng C1 phải ≈ none, in ra để kiểm) tới ≈6 (bị chặn nặng).
2. Cấu hình quyết định H1: `rate_down = 2,4 kbps` (giữa vùng bị chặn: down median 102 KiB > 80 KB nhưng p10 52 KiB < 80 KB; up median 25 KiB < 80 KB nên global phải nén). Các thành phần khác giữ nguyên: FedBuff K=4, QI-KAN 20k, Dirichlet 0,5, 8 seed.
3. Uplink global cũng đi qua codec: server gửi delta `global(t) − global(v_s)` nén cùng mức, vì server biết phiên bản `v_s` vệ tinh đang giữ.
4. Sự thật mặt đất về độ dài cửa sổ trong mô phỏng (giữ nguyên, xem tiếp Amendment 2) **là chính SGP4** (không có nguồn chính xác hơn). Vì thế `oracle` = `window_aware` với biên an toàn 0; khác biệt `oracle − window_aware` chỉ phản ánh biên an toàn `margin`. Cổng sống/chết của cơ chế vẫn là `permuted` (H1b). Thêm **phân tích độ nhạy** (không phải claim về độ chính xác TLE): tiêm sai số thời gian rise/set ε ~ N(0, σ), σ ∈ {0, 15, 30, 60} s vào lịch thật, giữ lịch dự báo nguyên — báo cáo accuracy@7d của `window_aware` theo σ.

---

## Amendment 2 — 18/09/2026, thang nén thăm dò (E6). **Không đụng H1–H4.**

**Căn cứ (đo ở mức codec, không phải ở kết quả H1).** Trên delta huấn luyện thật của QI-KAN 19,5k (`||δ||` = 1,03; 20.362 tham số): `q8` sai số tương đối 0,0098 tại 20.374 B; `topk20_q8` 0,6145 tại 12.228 B; `topk10_q4` 0,7662; `topk5_q4` 0,8566; `topk2_q4` 0,9161. Delta của mô hình nhỏ này **dày và biên độ đồng đều**, nên thưa hoá top-k mất phần lớn chuẩn. Thang preregister vẫn đơn điệu (byte giảm ⇒ sai số tăng), nên logic chọn mức của C1 không đổi; nhưng nó **thiếu** các mức lượng tử hoá dày rẻ hơn `q8` (q4 dày ≈ 10.193 B, q2 dày ≈ 5.103 B) vốn nhiều khả năng trội hơn top-k theo Pareto.

**Quyết định.**
1. **H1–H4 và mọi kết quả E2–E5 giữ nguyên thang preregister** (`none > q8 > topk20_q8 > topk10_q4 > topk5_q4 > topk2_q4`). Không chạy lại, không thay thế.
2. Thêm **E6, dán nhãn THĂM DÒ (post-hoc, không kiểm định khẳng định)**: thang mở rộng `none > q8 > q4 > q2 > topk20_q8 > topk10_q4 > topk5_q4 > topk2_q4`, so `window_aware` trên thang mở rộng với `window_aware` thang gốc, `fixed_q4`, `fixed_q2`, `permuted`, tại rate 1,2 và 2,4 kbps, 5 seed. Báo cáo là quan sát kèm chú thích "exploratory, chọn sau khi thấy số ở mức codec"; **không** dùng để hậu thuẫn H1.
3. Viết amendment này **trước khi chạy** E6; kết quả E6 dù tốt hay xấu đều báo cáo.

---

## Amendment 3 — 18/09/2026, sau khi có đủ 8 seed E3. Sửa **lỗi số học của kế hoạch phân tích**, không sửa giả thuyết.

**Sự việc.** Với n = 8 seed, p hai phía nhỏ nhất Wilcoxon signed-rank đạt được là 2/2⁸ = 0,0078. Family Holm của H1 có 7 so sánh (`window_aware` với `oracle`, `permuted`, `none_drop`, `fixed_q8`, `fixed_topk20_q8`, `fixed_topk10_q4`, `fixed_topk5_q4`, `fixed_topk2_q4` — trừ `oracle` trùng khít nên p = NaN, còn 7 kiểm định). Sàn p_Holm = 0,0078 × 7 = **0,0547 > 0,05**: ngưỡng "p_Holm < 0,05" của H1 **bất khả đạt với mọi dữ liệu có thể có**. Đây là lỗi số học lúc viết prereg; sàn này chỉ phụ thuộc n và cỡ family, **không phụ thuộc bất kỳ giá trị quan sát nào**, nên sửa nó không phải là p-hacking.

**Quyết định (viết trước khi chạy bổ sung).**
1. **Giữ nguyên family 7 so sánh** và ngưỡng p_Holm < 0,05, rank-biserial > 0,5.
2. **Nâng n từ 8 lên 16 seed** (thêm seed 8–15) **chỉ tại rate quyết định 2,4 kbps**, cho 9 cấu hình của family. Khi đó p_min = 2/2¹⁶ = 3,05e-5, sàn p_Holm = 2,1e-4 < 0,05 ⇒ ngưỡng trở nên đạt được. Báo cáo cả kết quả n = 8 và n = 16.
3. **Không** đổi metric primary (acc@7d) hay co-primary (AUC chuẩn hoá).

**Ghi nhận trước khi chạy thêm — H1a đã hỏng ở n = 8 vì lý do KHÔNG phải cỡ mẫu.** Co-primary đi ngược primary: `window_aware` − `fixed_q8` = **+0,0281** ở acc@7d nhưng **−0,1700** ở AUC (cả hai rank-biserial ±1,00, 8/8 seed cùng chiều). Đường cong cho thấy `fixed_q8` đạt ~88 % từ ngày 2 rồi tụt còn 84,3 % ở ngày 7, còn `window_aware` lên chậm (50,7 % ngày 1) rồi ổn định 87,1 %. ⇒ Theo đúng luật fallback đã preregister, **C1 không được tuyên bố là thắng nén cố định**; khung bài chuyển sang "harness mở + benchmark + kết quả hỗn hợp", và `window_aware` chỉ được phát biểu ở phạm vi: (i) thắng `permuted` (cổng cơ chế), (ii) thắng `none_drop` áp đảo, (iii) thua `fixed_q8` về AUC. Thêm 8 seed là để **kiểm định được** các phát biểu này, không phải để cứu H1a.

4. **Chỉ số ổn định (THĂM DÒ, dán nhãn rõ):** trung bình accuracy trên 24 giờ mô phỏng cuối, tính lại từ đường cong đã có (không chạy lại). Lý do: endpoint một thời điểm dao động mạnh ở cả hai nhánh. Không dùng để thay primary.

---

## Amendment 4 — 30/11/2026, bản journal. Viết và commit TRƯỚC mọi run journal (kể cả cổng W0).

**Lý do.** (1) Mở rộng lên journal cần số seed đồng đều (hội nghị lẫn 5/8/16 seed) và ablation giải thích kết quả hỗn hợp của H1. (2) **Harness hội nghị không tất định xuyên máy**: cùng commit, config, seed mà acc@7d của cấu hình quyết định lệch giữa các notebook Kaggle (seed 1: 0,8696 vs 0,8738; seed 5: 0,8802 vs 0,8936; seed 3: 0,8790 vs 0,8815). Probe local 30/11/2026: cùng job chạy một mình hay sau job khác cho cùng sha đường cong ⇒ không do lịch sử process; đối chiếu chéo các notebook chia đúng hai nhóm máy ⇒ do khác ISA CPU (kernel AVX2 vs AVX-512 của ATen/MKL/oneDNN). Vì vậy số hội nghị **giữ nguyên làm bản ghi của bài hội nghị**, còn bản journal **chạy lại toàn bộ** trên harness đã ghim số học. Đây là quyết định về độ tin cậy đo đạc, viết trước khi có bất kỳ số journal nào.

**Thay đổi harness (không đổi mô hình mô phỏng).** `src/determinism.py`: ghim `MKL_CBWR=AVX2,STRICT`, `ATEN_CPU_CAPABILITY=avx2`, `ONEDNN_MAX_CPU_ISA=AVX2`, 1 thread; mỗi run một process mới; mỗi dòng ghi model CPU + `curve_sha256`. Knob mới chỉ dùng cho ablation, mặc định giữ hành vi cũ (test `tests/test_journal.py::test_defaults_are_backward_compatible`).

**Cổng W0 (bắt buộc trước W1).** 8 job (seed 1 và 5; 6 job 1 ngày + 2 job 7 ngày của cấu hình quyết định) chạy ở 3 notebook độc lập. Qua khi mọi `curve_sha256` trùng nhau. Không qua → leo thang lần lượt: tắt mkldnn → `MKL_CBWR=COMPATIBLE` → `ATEN_CPU_CAPABILITY=default`, mỗi nấc chạy lại W0. Hết nấc mà vẫn lệch → fallback: mọi arm của cùng một seed chạy trong CÙNG notebook (ghép cặp cùng máy) và báo phương sai do phần cứng như một thành phần của sàn nhiễu. Canary 1 ngày chạy ở mọi notebook suốt chiến dịch; mọi canary lệch đều được báo.

**Thiết kế.** Seed 0–15 cho MỌI cell (n = 16; p_min Wilcoxon hai phía 3,05e-5). Base = cấu hình quyết định (QI-KAN 19,5k, FedBuff K=4, Dirichlet 0,5, 2,4 kbps, uplink 1/4). Lưới đầy đủ: `configs/journal/*.yaml` → `configs/journal/_plan.json` (cfg_hash chuẩn hoá, sha của plan ghi trong manifest mỗi shard). Cell cùng cấu hình ở nhiều nhóm chạy một lần và dùng chung.

### Kiểm định KHẲNG ĐỊNH (chỉ bốn mục này)

Thống kê: Wilcoxon signed-rank hai phía ghép cặp theo seed, Holm trong family, rank-biserial, bootstrap percentile 95 % (2.000 lần). Ngưỡng chung: Δ theo chiều dự đoán, p_Holm < 0,05 và |r_rb| > 0,5.

- **R1 — Replication H1 (seed 0–15, 2,4 kbps).** Family 7 so sánh: `window_aware` với `permuted`, `none_drop`, `fixed_q8`, `fixed_topk20_q8`, `fixed_topk10_q4`, `fixed_topk5_q4`, `fixed_topk2_q4` (oracle trùng cấu trúc, báo riêng, ngoài family). Primary acc@7d, co-primary AUC chuẩn hoá, ổn định last-24h. `best_fixed` = mức cố định có mean acc@7d cao nhất. **R1a (≡ H1a) xác nhận** khi và chỉ khi: wa − best_fixed đạt ngưỡng ở acc@7d, **và** AUC không ngược chiều có ý nghĩa (p_Holm < 0,05), **và** Δ acc@7d > 2σ sàn nhiễu (σ = std qua 16 seed của `window_aware`). **R1b (≡ H1b)**: wa − permuted đạt ngưỡng ở acc@7d. Kết quả R1 được báo cạnh phán quyết hội nghị, dù cùng hay khác.
- **R2 — Cổng cơ chế trên dataset thứ hai (RESISC45, seed 0–15, 2,4 kbps, QI-KAN ~25k).** Family 2: `window_aware` − `permuted` (thang prereg) và `window_aware[ext]` − `permuted[ext]`, acc@7d.
- **H5 — Thang Pareto (2,4 kbps).** `window_aware[ext]` − `window_aware[prereg]` > 0 về **AUC chuẩn hoá** (primary), acc@7d và last-24h báo kèm (Holm qua 3 chỉ số). Giả thuyết sinh từ E6 hội nghị (seed 0–4) ⇒ **kiểm định trên seed 5–15** (n = 11, p_min 9,8e-4); báo thêm n = 16 như mô tả.
- **H7 — Model-fits-window theo tỉ số uplink.** Ở mỗi tỉ số `rate_up_ratio` ∈ {1/8, 1/4, 1/2, 1} (downlink 2,4 kbps): head **linear tốt nhất** trong {none_drop, window_aware[ext]} > **QI-KAN 19,5k nén tốt nhất** trong {window_aware, window_aware[ext], fixed_q8, fixed_q4}, acc@7d. Chọn "tốt nhất" bằng mean trên seed 0–7, **kiểm định trên seed 8–15** (n = 8; giả thuyết sinh từ E5c hội nghị seed 0–7). Family Holm 4 tỉ số (sàn p_Holm 0,031 < 0,05). Dự đoán ghi trước: ở 1/8 linear fp32 (20,5 KB) không còn lọt cửa sổ uplink median (12,8 KiB) nên arm linear tốt nhất phải là bản nén; điểm giao cắt (tỉ số nhỏ nhất mà QI-KAN nén vượt linear) báo mô tả.

### THĂM DÒ (mô tả bằng mean ± bootstrap 95 % CI, kiểm định chỉ để tham khảo, không bôi đậm, mọi bảng/hình dán nhãn)

E1/E1b (tập trung; quét lr và n_freq — công bằng của phát hiện âm H2), E2 (FedAvg/FedProx/FedBuff), E3 ngoài 2,4 kbps, E4 (non-IID, thêm `fixed_q8` làm baseline), E5c, A1 (thang dense / skip_q8 / skip_q4), A2 (window-aware một chiều), A3 (error feedback both/client/server/none), B1 (rate 1,2–9,6 kbps), B3 (head × rate), C1 (Walker 4×5, 1/2/4 trạm), C2 (K ∈ {2, 4, 8}, trọng số staleness), C3 (margin × σ), C4 (14 ngày), D ngoài R2.

### Không được làm

1. Không thêm/bớt cell, seed, mức nén hay chỉ số sau khi thấy số journal (chạy bù job thiếu do timeout là được, không phải thay đổi thiết kế).
2. Không chọn lại `best_fixed`/"tốt nhất" của H7 bằng seed kiểm định.
3. Không đổi ngưỡng; không gộp số hội nghị với số journal trong cùng một kiểm định.
4. Mọi lần chạy, kể cả thất bại hoặc bị cắt giờ, ghi vào `docs/RESULTS.md` mục "Journal".

**Ghi nhận cổng W0 (30/11/2026, thực thi đúng thủ tục leo thang đã định ở trên; không đổi giả thuyết, cell, seed hay ngưỡng).** Nấc 0: hai notebook Intel Xeon @2.20GHz trùng sha từng byte, notebook AMD EPYC 7B12 lệch ⇒ không qua. Nấc 1 (tắt mkldnn): không đổi kết quả. Nấc 2 (`MKL_CBWR=COMPATIBLE,STRICT`): 8/8 notebook trùng sha từng byte, nhưng cả 8 đều là Intel nên chưa quan sát được máy AMD. Vì vậy nấc 2 được chốt làm mặc định, và tính tất định được **thi hành** thay vì chỉ giả định: sha của 2 canary ở nấc 2 ghi trong `configs/journal/canary_ref.json`. Mọi notebook của chiến dịch chạy canary trước; notebook không tái tạo đúng sha tham chiếu tự huỷ trước khi sinh dữ liệu. Như vậy mọi số journal tái lập từng byte trên cùng một nhánh số học. Nếu một máy AMD qua được canary, đó là bằng chứng thêm cho tính tất định chéo hãng và sẽ được báo cáo. Nấc 3 không cần dùng.

## Amendment 5 — 02/12/2026, sau khi có đủ 4.630 run journal. Lỗi cài đặt error feedback phía server; wave hiệu chỉnh 5 là PHÂN TÍCH ĐỘ NHẠY, không đổi phán quyết khẳng định.

**Phát hiện.** Ablation A3 (thiết kế để chẩn đoán vì sao top-k phân kỳ muộn) cho `fixed_topk20_q8`: EF cả hai phía 11,0 %, EF chỉ phía server 11,4 %, EF chỉ phía client 69,6 %, không EF 88,0 % (acc@7d, n = 16). Truy nguyên trong `src/fed/sim.py` (bước UP): server nén Δ_up = g − `server_view[sat]`, mà `server_view` là bản sao CHÍNH XÁC mô hình vệ tinh đang giữ (chỉ cộng phần đã gửi). Δ_up vì vậy đã chứa toàn bộ phần chưa gửi ở các lượt trước; `ErrorFeedback` phía server cộng residual đó thêm một lần nữa. Đây là bù sai số hai lần. Kiểm chứng số (`tests/test_journal.py::test_server_ef_double_counts_residual_amendment5`): sau 40 lượt uplink top-20 % 8-bit, sai số tương đối của bản sao trên vệ tinh là 126 khi bật EF server và 0,035 khi tắt; với q8 cả hai cách đều < 0,01. Lỗi có từ bản hội nghị. Thiết kế đúng là `ef=client`: EF ở client (Δ client tính trên mô hình cũ, phần chưa gửi sẽ mất nếu không giữ), còn server không cần residual vì đã trừ theo bản sao theo dõi.

**Hệ quả với kết quả đã có (giữ nguyên, không chạy lại, không sửa số).** (1) Mọi baseline top-k (`fixed_topk*`) trong E3, R1, E4 và bản hội nghị đo lỗi này, không đo top-k; các Δ rất lớn của wa so với top-k trong family R1 không được dùng làm bằng chứng cho window-aware. (2) Arm dùng mức top-k trên uplink (window_aware và permuted, các thang prereg/ext) bị ảnh hưởng một phần. (3) `fixed_q8`, `fixed_q4`, `none_drop` gần như không bị ảnh hưởng. Phán quyết R1, R2, H5, H7 theo Amendment 4 giữ nguyên như đã tính và được báo kèm cảnh báo này.

**Wave 5 (`configs/journal/f1_efcorr.yaml`, `f2_efcorr.yaml`, seed 0–15, ghi và commit TRƯỚC khi chạy).** Dán nhãn THĂM DÒ / ĐỘ NHẠY, mô tả bằng mean ± bootstrap 95 % CI; kiểm định chỉ để tham khảo, không bôi đậm.
- F1 (EuroSAT, QI-KAN 19,5k): rate {1,2; 2,4; 9,6} kbps × `ef=client` × {wa, wa_ext, perm, q8, q4, tk20, tk5}; `ef=none` × {wa_ext, tk20, tk5}; một trạm (Svalbard) × `ef=client` × {wa, wa_ext, perm, q8, q4, tk20}.
- F2 (RESISC45, ~25k): QI-KAN × `ef=client` × {wa, wa_ext, perm, q8, q4, tk20}; QI-KAN × `ef=none` × {wa_ext, tk20}; linear × `ef=client` × {wa_ext, q4, tk20}.

**Phân tích định trước cho wave 5.** (a) Ở mỗi rate, dưới `ef=client`: wa − {perm, q8, q4, tk20, tk5} và wa_ext − {perm, q8, q4, tk20, tk5}, ba chỉ số acc@7d / AUC / last-24h, Holm trong từng (rate, chỉ số). (b) RESISC45: wa − perm và wa_ext − perm dưới `ef=client` (độ nhạy của R2). (c) Với mỗi arm có cả ba chế độ: both − client − none. Câu trả lời mà wave 5 phải cho được: kết luận nào của R1/R2/H5 còn đứng khi bỏ lỗi EF server.

**Lý do không vi phạm mục "Không được làm" số 1.** Đây không phải chọn thêm cell để tìm kết quả đẹp. Lỗi cài đặt được phát hiện bằng chính ablation định trước (A3), và thiết kế gốc được giữ nguyên làm bản ghi. Wave 5 chỉ báo cạnh thiết kế gốc, không thay nó.

## Amendment 6 — 02/12/2026 17:15, TRƯỚC khi có bất kỳ output nào của wave 5 (5 notebook còn RUNNING, chưa tải gì về). Quy tắc định trước để ánh xạ kết quả thiết kế EF đúng vào phán quyết; theo review phương pháp ARS (methodology-focus, major revision).

**Lý do.** Review chỉ ra hai điều. (1) Lỗi EF server làm acc@7d của chính WA prereg tăng khoảng 5 điểm (A3: 85,7 khi EF cả hai phía, 80,6 khi chỉ EF client). (2) Mọi tương phản khẳng định R1b, R2, H5 đều dùng thang có mức top-k. Vì vậy câu "phán quyết Amendment 4 giữ nguyên" chỉ là bản ghi. Mọi phát biểu thực chất về WA trong bài journal phải dựa trên tương phản dưới thiết kế đúng (`ef=client`).

**Family hiệu chỉnh (Holm, m = 5; ngưỡng như Amendment 4: Δ theo chiều dự đoán, p_Holm < 0,05, |r_rb| > 0,5).** Mọi cell lấy từ F1/F2, trừ linear không nén (không nén nên EF không tác động).

| Mã | Tương phản | Chỉ số | Seed |
|---|---|---|---|
| R1b-c | `F1/r2400_efclient_wa` − `F1/r2400_efclient_perm` (EuroSAT, 2,4 kbps) | acc@7d | 0–15 |
| R2-c | `F2/qikan_efclient_wa` − `F2/qikan_efclient_perm` (RESISC45) | acc@7d | 0–15 |
| R2x-c | `F2/qikan_efclient_wa_ext` − `F2/qikan_efclient_perm` (thang khác nhau, báo kèm nhãn) | acc@7d | 0–15 |
| H5-c | `F1/r2400_efclient_wa_ext` − `F1/r2400_efclient_wa` | AUC chuẩn hoá | 5–15 |
| H7-c | `B2/u0p25_linear_none` − QI-KAN tốt nhất trong `F1/r2400_efclient_{wa, wa_ext, q8, q4}` (chọn bằng mean seed 0–7) | acc@7d | 8–15 |

**Quy tắc ánh xạ, áp cho từng mã.**
- **GIỮ:** tương phản hiệu chỉnh đạt ngưỡng.
- **HẠ MỨC:** mean Δ cùng chiều nhưng không đạt ngưỡng. Bài chỉ được viết "cùng chiều, không có ý nghĩa dưới thiết kế đúng".
- **RÚT:** mean Δ ngược chiều. Phán quyết Amendment 4 tương ứng chỉ còn là bản ghi; bài không dùng nó làm luận điểm.

Ở mọi mã, AUC và last-24h (và acc@7d với H5-c) được báo cạnh chỉ số chính. Tương phản nào có dấu khác nhau giữa các chỉ số thì gắn cờ trong bảng.

**Báo kèm (mô tả, không đổi quy tắc).**
- (i) So WA (`ef=client`) với từng baseline ở chế độ EF tốt nhất của baseline đó trong {client, none}. Chế độ tốt nhất chọn bằng seed 0–7, báo trên seed 8–15, chỉ ở những nơi đã chạy cả hai chế độ.
- (ii) Mức nén mà permuted thực sự chọn trên uplink và tỉ lệ gửi hỏng, để đo mức phơi nhiễm với lỗi EF.
- (iii) Mọi tương phản "WA so với cố định tốt nhất" (kể cả q4) theo từng chế độ liên kết trong F1 (1,2 / 2,4 / 9,6 kbps, một trạm) là THĂM DÒ, sinh giả thuyết.

**Không được làm.** Không đổi family, chỉ số, seed hay quy tắc sau khi tải output wave 5. Không gộp số `ef=both` với `ef=client` trong cùng một kiểm định.

## Amendment 7 — 02/12/2026 ~19:30, TRƯỚC khi đẩy wave 6 và TRƯỚC khi tải bất kỳ output nào của wave 5 (5 notebook wave 5 còn RUNNING). Wave 6: kiểm định KHẲNG ĐỊNH trên seed MỚI 16–31, dưới thiết kế EF đúng (`ef=client`).

**Lý do.** Review phương pháp ARS (W1, W4, W5) chỉ ra ba điều. Phán quyết khẳng định của Amendment 4 được tính trên bản cài lỗi. Amendment 5–6 chỉ là độ nhạy. Bản đồ chế độ "WA có ích khi liên lạc khan hiếm" được ghép hậu nghiệm. Wave 6 lặp lại các kiểm định chính và kiểm định trước bản đồ chế độ, trên seed chưa từng chạy (16–31), với thiết kế đúng. Cell ở `configs/journal/g1_confirm.yaml` (nhóm G1, EuroSAT, QI-KAN 19,5k) và `g2_confirm.yaml` (nhóm G2, RESISC45, QI-KAN ~25k), 30 cell × 16 seed = 480 run.

**Ngưỡng chung (như Amendment 4).** Wilcoxon signed-rank hai phía ghép theo seed; Δ theo chiều dự đoán; p_Holm < 0,05; |r_rb| > 0,5. Báo kèm bootstrap 95 % CI và Hodges–Lehmann với CI chính xác.

**Family A7-1, lặp lại (Holm, m = 3).**

| Mã | Tương phản (`ef=client`, seed 16–31) | Chỉ số |
|---|---|---|
| R1b-r | `G1/efclient_wa` − `G1/efclient_perm` (EuroSAT, 2,4 kbps, 4 trạm) | acc@7d |
| R2-r | `G2/qikan_efclient_wa` − `G2/qikan_efclient_perm` (RESISC45) | acc@7d |
| H5-r | `G1/efclient_wa_ext` − `G1/efclient_wa` | AUC chuẩn hoá |

**Family A7-2, giá trị thông tin cửa sổ ở chế độ khan hiếm (Holm, m = 8).** Có 4 chế độ ρ:
- 1 trạm: `gssvalbard`;
- 2 trạm: `gssvalbard+punta_arenas`;
- 1,2 kbps: `r1200`;
- uplink 1/8: `u0p125`.

Mỗi ρ có 2 thang L ∈ {prereg (`wa`), Pareto (`wa_ext`)}. Tương phản là `G1/<ρ>_efclient_<L>` − `G1/<ρ>_efclient_q4`, trên acc@7d. Chế độ ρ được kết luận "thông tin cửa sổ có giá trị" khi ít nhất một thang đạt ngưỡng trong family Holm m = 8.

q4 cố định là chính sách không dùng thông tin mạnh nhất. Nó được chọn bằng dữ liệu thăm dò trên seed 0–15 (A1, B1, B2, C1), độc lập với seed kiểm định.

**Báo kèm (mô tả, không bôi đậm).**
- AUC và last-24h của mọi tương phản khẳng định, kèm cờ khi khác dấu.
- WA − q8 (`ef=client`) và WA − top-20 % 8-bit ở chế độ EF tốt nhất của nó (`ef=none`, theo A3), ở mọi chế độ.
- Vùng cơ sở (2,4 kbps, 4 trạm): WA − q4. Dự đoán là ≤ 0. Chỉ báo CI, vì không kiểm định được giả thuyết không.
- R2 với thang Pareto: `G2/qikan_efclient_wa_ext` − `G2/qikan_efclient_perm`.

**Quan hệ với các amendment trước.**
- Amendment 4 (thiết kế lỗi, seed 0–15) là bản ghi.
- Amendment 6 (thiết kế đúng, seed 0–15) là độ nhạy, với quy tắc GIỮ / HẠ MỨC / RÚT.
- **Amendment 7 (thiết kế đúng, seed 16–31) quyết định câu chữ "confirmed" cho thiết kế đúng trong bài journal.** Nếu A6 và A7 khác chiều thì báo cả hai và không viết "confirmed".

**Không được làm.**
- Không đổi family, chỉ số, thang, baseline hay seed sau khi thấy output wave 5 hoặc wave 6.
- Không gộp seed 0–15 với 16–31 trong cùng một kiểm định.
- Chạy bù job thiếu do timeout là được.
