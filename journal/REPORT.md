# Paper #5, bản journal: báo cáo kết quả thực nghiệm

*Window-aware compression cho federated learning qua chòm vệ tinh LEO.*
Phiên bản 1.1 · 02/12/2026 · 4.630 run đã gộp; wave hiệu chỉnh 5 (672 run) đang chạy. Đã qua một vòng review phương pháp ARS (mục 10, toàn văn ở `REVIEW_ARS.md`) và đã sửa theo đó.

Mọi con số trong báo cáo này sinh tự động từ `results/j/` bằng các script nêu ở mục 9. Accuracy tính theo %, mean qua 16 seed.
- Khoảng tin cậy: bootstrap 95 % theo seed (2.000 lần).
- Kiểm định: Wilcoxon signed-rank ghép cặp theo seed, hai phía. Cặp có hiệu bằng 0 bị bỏ; dùng phân phối null chính xác khi không có ties. Hiệu chỉnh Holm trong từng family.
- Δ là hiệu mean ghép cặp, đơn vị điểm phần trăm. Với các kiểm định khẳng định có thêm ước lượng Hodges–Lehmann, tức đúng estimand của signed-rank, kèm CI chính xác.
- Trong bảng, dấu ± là độ lệch chuẩn qua seed.

---

## 0. Tóm tắt

**Bốn kiểm định khẳng định (định trước ở Amendment 4, trước mọi run):**

| Kiểm định | Câu hỏi | Kết quả | Phán quyết |
|---|---|---|---|
| R1a (lặp lại H1a) | Window-aware (WA) thắng mức cố định tốt nhất ở 2,4 kbps? | best fixed = q8. acc@7d Δ = +0,65 [−0,65; +1,99], p_Holm = 0,43. AUC Δ = −18,1, có ý nghĩa và **ngược chiều**. Sàn nhiễu 2σ = 4,3 | **Không xác nhận** (như bản hội nghị) |
| R1b (lặp lại H1b) | WA thắng đối chứng hoán vị lịch? | acc@7d +6,6 [3,8; 9,2], p_Holm = 8,5e-4, r = 0,91; AUC +3,4; last-24h +3,5 | **Xác nhận**, nhưng đây là kiểm tra thao tác ("thông tin cửa sổ sai thì hại"), không đo giá trị của thông tin (mục 3.1) |
| R2 | Cơ chế H1b có lặp lại trên RESISC45 (45 lớp)? | WA − perm +13,1 [10,5; 15,7]; WA-Pareto − perm-Pareto +14,0 [10,0; 18,6]; p_Holm = 6,1e-5 | **Xác nhận** |
| H5 | Thang Pareto thắng thang prereg về AUC? (kiểm trên seed 5–15) | AUC +9,2 [7,8; 10,8], p_Holm = 0,003; acc@7d +3,3; **last-24h −5,6** (ngược chiều) | **Xác nhận** (AUC), kèm cái giá về ổn định |
| H7 | Head linear thắng QI-KAN nén tốt nhất ở mọi tỉ số uplink? (kiểm trên seed 8–15) | Δ +4,9 đến +6,7 ở cả 4 tỉ số 1/8, 1/4, 1/2, 1; p_Holm = 0,031 (sàn của n = 8) | **Xác nhận**, không có điểm giao cắt |

**Năm điều thầy cần biết trước khi viết:**

1. **Harness đã tất định.**
   - Cả 4.630 run được ghim số học: MKL CNR, AVX2, 1 thread.
   - Canary trùng sha từng byte ở mọi notebook, 0 bản sao lệch.
   - Hạn chế: mọi run đều chạy trên Intel Xeon, nên tính tất định chéo hãng chưa kiểm được.
2. **Phát hiện lỗi cài đặt error feedback phía server**, có từ bản hội nghị (mục 4).
   - Server nén Δ = g − bản sao vệ tinh đang giữ, mà Δ đó *đã* chứa phần chưa gửi. EF server cộng phần dư thêm lần nữa, tức bù sai số **hai lần**.
   - Với top-k, mô hình trên vệ tinh phân kỳ: sai số bản sao 126 lần sau 40 lượt uplink. Với q8 hầu như vô hại.
   - Hệ quả: **mọi baseline top-k (ở E3, R1, E4 và bản hội nghị) đo lỗi này, không đo top-k.** Tắt EF thì top-20 % đạt 88,0 % và AUC 85,2, cao nhất trong mọi arm QI-KAN ở 2,4 kbps.
   - **Lỗi cũng thổi phồng chính WA.** acc@7d của WA prereg là 85,7 dưới thiết kế lỗi, nhưng chỉ 80,6 dưới thiết kế đúng (`ef=client`), độ lệch chuẩn qua seed tăng từ 2,2 lên 7,0. Ở 2,4 kbps, WA dưới thiết kế đúng thấp hơn q8 khoảng 4,4 điểm.
   - Wave 5 đang chạy lại các so sánh cốt lõi với thiết kế đúng (Amendment 5).
   - **Amendment 6** được commit lúc 17:15, *trước* khi có output wave 5. Nó định trước cách ánh xạ kết quả sang GIỮ / HẠ MỨC / RÚT cho từng phán quyết R1b, R2, H5, H7. Mọi phát biểu thực chất về WA trong bài sẽ dựa trên family hiệu chỉnh này (Bảng `tab_A6`).
3. **Ở 2,4 kbps, một mức cố định chọn đúng (q4) tốt ngang hoặc hơn WA.**
   - So với WA-Pareto: acc ngang nhau (88,8 vs 88,8), nhưng AUC cao hơn 10,2 điểm và last-24h cao hơn 13,1 điểm.
   - q4 không nằm trong family R1 đã định trước, nên đây là phát hiện thăm dò.
   - WA chỉ thắng rõ ở các chế độ mà không mức cố định nào lọt phần lớn cửa sổ:
     - 1,2 kbps: +3,7 điểm acc so với q4, nhưng AUC thua 26 điểm;
     - một trạm mặt đất: +7,4 so với q4, +17,0 so với q8;
     - uplink 1/8: +2,2 so với q4.
4. **"Model-fits-window" đứng vững nhưng cần nói lại cho chính xác.**
   - Head linear 5,1k không nén đạt 93,4 %, thắng mọi cấu hình QI-KAN ở mọi tỉ số uplink (H7).
   - Tuy nhiên MLP 19,4k nén bằng thang Pareto đạt 94,0 %, cao hơn linear 0,4–0,6 điểm acc nhưng thấp hơn 2,7 điểm AUC.
   - Vậy thông điệp nên là "**chọn mô hình sao cho bản cập nhật (sau nén) lọt cửa sổ**", thay vì "mô hình nhỏ nhất luôn thắng".
5. **Họ head QI-KAN âm tính, nhưng một phần do siêu tham số.**
   - Ở ngân sách 19,5k, tập trung: QI-KAN (n_freq = 3, mặc định) đạt 89,6 %, MLP 94,9 %, linear 94,8 %.
   - Với **n_freq = 1**, QI-KAN đạt 93,9 %. Với n_freq = 5 và 8, độ chính xác sụp (63,7 % và 21,1 %).
   - Bài journal phải báo cả quét n_freq. Nếu không, reviewer sẽ nói so sánh không công bằng.

---

## 1. Những gì đã thay đổi so với bản hội nghị

| Hạng mục | Bản hội nghị (LNCS, 09/2026) | Bản journal |
|---|---|---|
| Số seed | 5, 8 hoặc 16 tuỳ thí nghiệm, caption không ghi n | **16 seed cho mọi cell**, caption ghi n |
| Tính tất định | Cùng commit/config/seed mà acc@7d lệch tới 1,3 điểm giữa các notebook (máy AVX2 vs AVX-512) | Ghim số học + canary bắt buộc; notebook lệch canary tự huỷ trước khi sinh dữ liệu; 0 sha lệch / 4.630 run |
| Định danh run | `rid` phụ thuộc vị trí trong lưới; manifest bị ghi đè | `cfg_hash` chuẩn hoá + seed; manifest theo shard; khử trùng lặp cấu hình dùng chung giữa các nhóm |
| Thống kê | Gom theo (rate, scheduler, noise) | Ghép cặp theo **cell** (`cfg_hash`); family Holm khai báo trước |
| Dataset | EuroSAT | EuroSAT + **RESISC45** (45 lớp, 31.500 ảnh) |
| Ablation | Không có | A1–A3 (cơ chế), B1–B3 (chế độ liên kết), C1–C4 (hình học + FL), D (dataset 2), E1b (quét lr / n_freq), F (hiệu chỉnh EF) |
| Lỗi đã vá | | Nhãn "Linear 19k" ở `fig_e5c` (thực là 5.130 tham số); lẫn KiB/KB; macro `\paramsLinear` = 5.133 (cộng cả 12 B header); "nine schedulers" đếm cả oracle, vốn trùng khít WA; con số gõ tay trong văn xuôi |
| Lỗi mới phát hiện | | EF phía server cộng phần dư hai lần (mục 4). Bản hội nghị cũng chịu lỗi này |

Số liệu bản hội nghị **giữ nguyên làm bản ghi** và không trộn vào kiểm định journal.

---

## 2. Thiết kế chiến dịch và tái lập

- **Cấu hình cơ sở (cấu hình quyết định):**
  - Head QI-KAN 19,5k tham số trên đặc trưng ResNet18 đông lạnh, EuroSAT.
  - 20 vệ tinh Planet Flock từ TLE thật, 4 trạm mặt đất, mặt nạ 10°, 7 ngày, SGP4.
  - FedBuff K = 4, Dirichlet α = 0,5.
  - Downlink 2,4 kbps, uplink = downlink/4, overhead 10 s mỗi pass.
- **Lưới:**
  - 19 nhóm khai báo 359 dòng cell. Nhiều nhóm dùng chung một cấu hình, nên chỉ còn 292 cấu hình duy nhất.
  - Số run: 289 cấu hình × 16 seed + 3 cấu hình cổng W0 (1 ngày) × 2 seed = **4.630 run duy nhất**.
  - Wave 5 thêm 672 run.
  - Cấu hình ở `configs/journal/*.yaml`, kế hoạch ở `configs/journal/_plan.json`.
- **Seed điều khiển gì:** phân hoạch dữ liệu, khởi tạo và thứ tự SGD. **Mọi seed dùng chung một lịch pass SGP4** (một snapshot TLE, một mốc bắt đầu). Vì vậy suy diễn là có điều kiện trên một lịch pass đã thực hiện (mục 7).
- **Tài nguyên:** Kaggle CPU (4 vCPU, tối đa 5 notebook song song). 20 notebook sản xuất trong 4 lượt, mỗi notebook ≤ 11 giờ, cộng 8 notebook cổng W0. GPU chỉ dùng 397 s, để trích đặc trưng RESISC45.
- **Tất định:**
  - `src/determinism.py`: `MKL_CBWR=COMPATIBLE,STRICT`, `ATEN_CPU_CAPABILITY=avx2`, oneDNN ISA AVX2, tắt mkldnn, 1 thread, mỗi run một process mới.
  - Mỗi dòng kết quả ghi model CPU và `curve_sha256`.
  - Cổng W0 cần leo thang tới nấc 2. Nấc 0 lệch giữa Intel và AMD; nấc 1 (tắt mkldnn) không đổi kết quả; nấc 2 cho 8/8 notebook trùng sha từng byte.
  - Từ đó mọi notebook chạy canary trước, so với sha tham chiếu (`configs/journal/canary_ref.json`).
  - **Phạm vi đã kiểm:** cả 4.630 run chạy trên Intel Xeon @ 2,20 GHz, torch 2.11.0+cpu, glibc 2.39, kernel AVX2. Tất định chéo hãng CPU **chưa được chứng minh**.
  - Đặc trưng RESISC45 được trích một lần trên GPU, ngoài nhánh CPU đã ghim, và phân phối kèm sha256 `4f341a48…`.
  - Câu chữ trong bài nên là "bit-identical giữa các notebook cùng model CPU dưới stack đã ghim", không dùng "cross-machine".
- **Preregistration:** `docs/preregistration.md`.
  - Amendment 4 (30/11/2026) viết và commit **trước** mọi run journal.
  - Amendment 5 (02/12/2026) ghi lỗi EF và wave 5 **trước** khi chạy wave 5.
- **Chỉ số:**
  - acc@7d: độ chính xác của mô hình toàn cục ở cuối ngày 7.
  - AUC: diện tích dưới đường accuracy theo thời gian, chuẩn hoá về [0, 100]. Đo tốc độ học và mức ổn định suốt cả quá trình.
  - last-24h: accuracy trung bình 24 giờ cuối. Đo độ ổn định lúc kết thúc.

---

## 3. Kết quả khẳng định

### 3.1 R1: lặp lại H1 (Bảng `tab_R1`, `tab_confirmatory`; Hình 3, 4)

Ở 2,4 kbps, WA thang prereg đạt **85,7 %**. Mức cố định tốt nhất trong family định trước là q8 với 85,0 %.

| WA − arm | acc@7d | AUC | last-24h |
|---|---|---|---|
| permuted | **+6,6** [3,8; 9,2] | **+3,4** [2,4; 4,5] | **+3,5** [1,6; 5,7] |
| fixed q8 (best fixed) | +0,65 [−0,65; 2,0], ns | **−18,1** [−19,0; −17,1] | **−5,8** [−7,1; −4,3] |
| none (không nén) | +69,7 | +48,4 | +63,7 |
| top-20 % / 10 % / 5 % / 2 % | +60 đến +75 | +31 đến +45 | +53 đến +68 |

- **R1a không xác nhận.** Cả ba điều kiện đều trượt: primary không có ý nghĩa, AUC ngược chiều có ý nghĩa, và Δ nhỏ hơn 2σ = 4,3.
- **R1b xác nhận, nhưng phải hiểu cho đúng.**
  - Đối chứng hoán vị đưa cho scheduler độ dài cửa sổ **sai**: lấy từ pass khác. Nên tương phản này đo cái hại của thông tin sai. Nó là một **kiểm tra thao tác**: scheduler thực sự dùng thông tin nó nhận.
  - **Giá trị** của thông tin cửa sổ phải đo bằng hiệu giữa chính sách tốt nhất *có* thông tin và chính sách tốt nhất *không có* thông tin (mức cố định tốt nhất).
  - Ở 2,4 kbps hiệu đó âm: q4 cố định đạt 88,7 so với WA 85,7, và AUC 83,3 so với 64,2.
  - Bài journal không được viết "giá trị của thông tin cửa sổ đã được xác nhận".
- Oracle (biết trước độ dài cửa sổ) trùng WA **từng bit**. Lý do: không có nhiễu dự báo, nên dự báo SGP4 chính là oracle. Vì vậy oracle được báo riêng, ngoài family.
- **Cảnh báo:** các Δ khổng lồ so với top-k là sản phẩm của lỗi EF (mục 4), không phải bằng chứng cho WA. Khi viết bài không được dùng chúng làm luận điểm.

### 3.2 R2: cơ chế trên RESISC45 (Bảng `tab_D`)

QI-KAN khoảng 25k, 45 lớp, 2,4 kbps:

| Arm | acc@7d |
|---|---|
| WA prereg | 52,3 |
| permuted | 39,2 |
| WA Pareto | 58,2 |
| permuted Pareto | 44,3 |

- Cả hai so sánh đạt ngưỡng: Δ = +13,1 và +14,0, r_rb = 1,0 (cả 16 seed cùng chiều).
- Cơ chế "biết cửa sổ thì chọn mức nén tốt hơn" tổng quát hoá sang dataset thứ hai, và hiệu ứng ở đây còn lớn hơn EuroSAT (+6,6).

### 3.3 H5: thang Pareto (Bảng `tab_A1`)

Thang Pareto thêm mức dense 4-bit và bỏ top-20 %. Kết quả trên seed held-out 5–15:

| Chỉ số | Δ (Pareto − prereg) | p_Holm |
|---|---|---|
| AUC (primary) | **+9,2** [7,8; 10,8] | 0,003 |
| acc@7d | +3,3 [2,4; 4,2] | 0,003 |
| last-24h | **−5,6** [−7,5; −3,8] | 0,003 |

H5 xác nhận trên chỉ số primary. Nhưng thang Pareto có những cú sụt sâu và đồng bộ trong ngày cuối: một số seed rơi xuống 38–56 %. Vì vậy acc@7d một thời điểm của nó dễ vỡ, và last-24h kém hơn.

### 3.4 H7: model-fits-window khi bỏ giả định uplink 1:4 (Bảng `tab_B2`; Hình 6b, 7)

Chọn arm tốt nhất trên seed 0–7, kiểm định trên seed 8–15 (n = 8):

| Tỉ số uplink | Linear tốt nhất (mean 16 seed) | QI-KAN nén tốt nhất | Δ kiểm định |
|---|---|---|---|
| 1/8 | WA-Pareto 93,6 | WA prereg 86,5 | +6,7 [5,6; 7,8] |
| 1/4 | WA-Pareto 93,6 | q4 88,7 | +4,9 [4,4; 5,4] |
| 1/2 | không nén 93,7 | WA-Pareto 88,5 | +5,5 [5,1; 6,0] |
| 1 | không nén 93,6 | q8 88,6 | +5,1 [4,5; 5,6] |

- Cả 4 tỉ số đều xác nhận, với p_Holm = 0,031. Đây là giá trị nhỏ nhất đạt được với n = 8 và Holm 4 phép thử.
- Dự đoán ghi trước được xác nhận: ở 1/8, linear fp32 (20,5 KB) không còn lọt cửa sổ median 12,8 KiB. Linear không nén rơi xuống 76,3 %, nên arm linear tốt nhất phải là bản nén.
- **Không có điểm giao cắt.** Khoảng cách 5 điểm gần như bằng khoảng cách ở chế độ tập trung (linear 94,8 so với QI-KAN 89,6). Nói cách khác, H7 phần lớn phản ánh **năng lực của head**. Cửa sổ chỉ quyết định thêm ở tỉ số 1/8.
- **Câu chữ cho bài:** "head linear nhỏ thắng QI-KAN *ở cấu hình mặc định* (n_freq = 3) ở mọi tỉ số uplink".
  - H7 không cô lập được hiệu ứng "lọt cửa sổ", vì hai arm khác nhau cả họ head, kích thước lẫn cách nén.
  - Muốn cô lập thì phải giữ nguyên head và chỉ đổi việc bản cập nhật có lọt hay không. Ví dụ MLP 19,4k không nén so với có nén: 71,5 so với 94,0 ở 2,4 kbps (B3).

---

## 4. Lỗi error feedback phía server và phân tích độ nhạy (Amendment 5)

**Cơ chế lỗi** (`src/fed/sim.py`, bước UP):
- Server giữ `server_view[sat]`, bản sao chính xác mô hình mà vệ tinh đang giữ, và nén Δ = g − `server_view[sat]`.
- Phần chưa gửi ở các lượt trước vì vậy đã nằm sẵn trong Δ. `ErrorFeedback` phía server lại cộng residual đó thêm một lần.
- Thiết kế đúng là chế độ `ef=client`:
  - EF ở client: Δ client tính trên mô hình cũ, phần chưa gửi sẽ mất nếu không giữ.
  - Server không giữ residual, vì phép trừ theo bản sao đã tự bù.

**Kiểm chứng** (`tests/test_journal.py::test_server_ef_double_counts_residual_amendment5`): sau 40 lượt uplink với mô hình server liên tục thay đổi, sai số tương đối của bản sao trên vệ tinh là:

| Mức nén | EF server bật | EF server tắt |
|---|---|---|
| top-20 % 8-bit | **126** (phân kỳ) | 0,035 |
| top-5 % 4-bit | **245** | 0,083 |
| q8 | 0,001 | 0,000 |

**Bằng chứng từ ablation A3** (đã định trước để chẩn đoán vì sao top-k phân kỳ muộn), acc@7d ở 2,4 kbps, n = 16:

| Arm | EF cả hai phía (prereg) | chỉ client (đúng) | chỉ server | tắt EF |
|---|---|---|---|---|
| top-20 % 8-bit | 11,0 | 69,6 | 11,4 | **88,0** (AUC 85,2) |
| top-5 % 4-bit | 24,2 | | | **85,5** |
| WA prereg | 85,7 (AUC 64,2) | 80,6 (AUC 66,4) | 85,6 | 80,0 (AUC 68,3) |
| WA Pareto | 88,8 (AUC 73,1) | | | 88,4 (AUC **81,2**, last-24h **83,9**) |
| q8 | 85,0 | | | 84,9 |

**Đọc kết quả:**
- **Lỗi thổi phồng acc@7d của chính WA prereg** khoảng 5 điểm: 85,7 dưới thiết kế lỗi, 80,6 dưới thiết kế đúng, và độ lệch chuẩn qua seed tăng từ 2,2 lên 7,0. Ở 2,4 kbps, WA prereg vốn dùng top-k cho 22 % số lượt uplink.
- Lỗi giải thích hoàn toàn "top-k phân kỳ muộn" của bản hội nghị.
- Ngay cả EF client đúng cũng làm hại top-k trong FedBuff bất đồng bộ (69,6 so với 88,0), có lẽ vì residual tích luỹ trên mô hình cũ.
- Với WA, lỗi chỉ giải thích một phần độ hụt AUC:
  - Tắt EF server, AUC chỉ tăng 2,2 điểm.
  - Ablation A2 (mục 5.1) cho thấy phần lớn độ hụt AUC đến từ việc **WA chọn top-k trên uplink**: vệ tinh nhận một mô hình toàn cục không đầy đủ rồi huấn luyện trên đó. Đây là tính chất của thiết kế, không phải lỗi.

**Wave 5 (đang chạy, 5 notebook, dự kiến xong khoảng 01:30 ngày 03/12/2026):**
- Chạy lại các so sánh cốt lõi dưới `ef=client`: rate 1,2 / 2,4 / 9,6 kbps × {WA, WA-Pareto, permuted, q8, q4, top-20 %, top-5 %}.
- Thêm `ef=none` cho WA-Pareto và top-k; một trạm mặt đất; RESISC45.
- Kết quả sẽ vào Bảng `tab_F1`, `tab_F2`, `tab_A6` và Hình 12.

**Amendment 6.** Commit `0195f5b` lúc 17:15, khi 5 notebook wave 5 còn RUNNING và chưa tải gì về.
- Phán quyết Amendment 4 giữ nguyên làm **bản ghi**. Mọi phát biểu thực chất về WA dựa trên family hiệu chỉnh (Holm, m = 5, ngưỡng như cũ), mỗi mã bị ánh xạ cơ học sang **GIỮ / HẠ MỨC / RÚT**.
- Năm mã trong family:
  - **R1b-c:** WA − permuted, EuroSAT 2,4 kbps.
  - **R2-c:** WA − permuted, RESISC45.
  - **R2x-c:** WA-Pareto − permuted, RESISC45.
  - **H5-c:** Pareto − prereg về AUC, seed 5–15.
  - **H7-c:** linear không nén − QI-KAN tốt nhất dưới `ef=client`, tỉ số 1/4, seed 8–15.
- Báo kèm (mô tả):
  - mỗi baseline ở chế độ EF tốt nhất của nó (chọn bằng seed 0–7);
  - mức nén uplink và tỉ lệ gửi hỏng của permuted, tức mức phơi nhiễm với lỗi;
  - dấu của AUC và last-24h cạnh chỉ số chính.
- **Đọc trước khi có số:** bài journal chỉ được viết "đã xác nhận" cho mã nào được GIỮ. Thầy nên chuẩn bị sẵn văn bản cho cả hai khả năng.

---

## 5. Kết quả thăm dò

*(Không có kiểm định khẳng định. Mô tả bằng mean ± CI. Mọi bảng và caption đều dán nhãn "Exploratory". Toàn bộ mục này chạy trên thiết kế EF lỗi, nên mọi arm có mức top-k đều bị ảnh hưởng. Có 858 tương phản ghép cặp không hiệu chỉnh xuyên các nhóm, nên vài CI không chứa 0 là chuyện có thể xảy ra do ngẫu nhiên. Các "chế độ mà WA thắng" dưới đây là **sinh giả thuyết**; muốn thành đóng góp thì phải có kiểm định định trước trên seed mới và thiết kế EF đúng (mục 6).)*

### 5.1 Cơ chế: vì sao WA hành xử như vậy (A1–A3; Hình 5; Bảng `tab_A1`, `tab_A2`, `tab_A3`)

**A1, thành phần thang nén** (acc@7d / AUC):

| Chính sách | 2,4 kbps | 1,2 kbps |
|---|---|---|
| WA prereg (none, q8, top-k) | 85,7 / 64,2 | **86,7** / 55,7 |
| WA Pareto | 88,8 / 73,1 | 84,1 / 61,8 |
| WA dense (none, q8, q4, q2) | 88,8 / 76,4 | 64,1 / 64,9 |
| WA "q4 hoặc bỏ lượt" | 88,8 / **82,1** | 83,0 / **82,0** |
| WA "q8 hoặc bỏ lượt" | 85,0 / 82,3 | 17,1 |
| cố định q4 | 88,7 / **83,3** | 83,1 / 81,9 |
| cố định q8 | 85,0 / 82,3 | 17,1 |
| cố định q2 | 11,2 | 10,4 |
| permuted | 79,0 / 60,8 | 85,6 / 53,3 |

- **Điều quyết định ở 2,4 kbps là có sẵn mức dense 4-bit.** Mọi thang chứa q4 đều đạt khoảng 88,8. Các mức top-k làm mất ổn định.
- WA "q4 hoặc bỏ lượt" gần như trùng cố định q4. Nghĩa là ở rate này, phần "nhận biết cửa sổ" không còn đóng góp gì.
- **Ở 1,2 kbps, q8 không bao giờ lọt cửa sổ uplink**, còn q4 chỉ lọt 76 % số pass. Lúc đó WA prereg đạt acc cao nhất (86,7) nhờ dùng top-k trên uplink cho 100 % số lượt, nhưng AUC chỉ 55,7. Lưu ý chế độ này chịu lỗi EF nặng nhất; wave 5 sẽ đo lại.
- 2-bit phá mô hình ở mọi rate.

**Tỉ lệ mức nén WA thực sự chọn** ở 2,4 kbps (Hình 5b):

| Chiều | Thang | Phân bố mức nén |
|---|---|---|
| Downlink (vệ tinh → đất, cập nhật client) | mọi thang | fp32 77 %, q8 22 % |
| Uplink (đất → vệ tinh, mô hình toàn cục) | prereg | q8 77 %, top-20 % 15 %, top-10 % 7 % |
| Uplink | Pareto | q8 77 %, q4 17 %, top-10 % 5 % |

**A2, WA chỉ một chiều:**

| Cấu hình | acc@7d | AUC |
|---|---|---|
| q8 down + WA up | 88,4 | 64,8 |
| WA down + q8 up | 83,0 | 82,5 |

Cả lợi ích về acc lẫn độ hụt AUC đều đến từ WA trên **uplink**, tức mô hình toàn cục gửi lên vệ tinh.

**A3, error feedback:** xem mục 4.

### 5.2 Chế độ liên kết (B1–B3; Hình 6; Bảng `tab_B1`, `tab_B2`, `tab_B3`)

**B1, quét rate 1,2–9,6 kbps** (QI-KAN 19,5k):
- Từ 3,6 kbps trở lên, mọi chính sách nén hợp lý hội tụ về khoảng 88,5. Ở 9,6 kbps không nén cũng đạt 85,0.
- Vùng phân biệt chỉ nằm ở 1,2–2,4 kbps.
- **WA prereg không đơn điệu**: 86,7 (1,2), 70,0 (1,8), 85,7 (2,4). Trong khi đó WA-Pareto ổn định (84,1 / 88,2 / 88,8) và q4 cũng vậy (83,1 / 88,8 / 88,7).
- q8 sụp ở 1,2 kbps (17,1) vì không lọt cửa sổ.

**B2, tỉ số uplink:**
- Ở 1/8, q8 sụp (16,5). WA prereg 86,5 hơn q4 84,3 (+2,2 [0,8; 3,5]).
- Ở 1/2 và 1, mọi chính sách nén đạt khoảng 88,6. Ở tỉ số 1, QI-KAN không nén cũng đạt 84,2.

**B3, head theo rate:**
- Linear không nén đạt 93,4–93,8 từ 1,8 kbps trở lên, nhưng chỉ 76,9 ở 1,2 kbps.
- MLP 19,4k cần nén. Không nén: 9,8 % ở 1,2 kbps, 69–72 % ở 1,8–4,8 kbps, 92,7 % ở 9,6 kbps. Với WA-Pareto: 93,0–94,1 ở mọi rate.

### 5.3 Độ vững (C1–C4, E2, E4; Hình 8, 9; Bảng `tab_C`, `tab_C3`, `tab_E4`, `tab_E2`)

**C1, hình học** (acc@7d):

| Arm | Walker 4×5 | 2 trạm | 1 trạm (Svalbard) |
|---|---|---|---|
| WA prereg | 88,1 | **75,5** | **69,5** |
| WA Pareto | 88,3 | 71,1 | 67,5 |
| permuted | 88,2 | 70,9 | 59,0 |
| q4 | 88,3 | 72,6 | 62,1 |
| q8 | 88,4 | 63,0 | 52,5 |

- Chòm Walker có pass dài và đều, nên mọi arm như nhau.
- **Lợi thế của WA tăng khi liên lạc khan hiếm.** Ở 1 trạm: WA − q8 = +17,0 [12,2; 22,5]; WA − q4 = +7,4 [1,9; 13,2]; WA − perm = +10,5 [4,6; 16,5].
- AUC ở 1–2 trạm thấp với mọi arm (39–52).
- **Đây là chế độ tốt nhất để "bán" WA trong bài journal.**

**C2, FedBuff:**
- K = 4 hoá ra là điểm xấu:
  - với WA, K = 2 cho 88,9 và K = 8 cho 88,1, so với 85,7 ở K = 4;
  - với q8, K = 2 cho 87,9 và K = 8 cho 88,7, so với 85,0.
- Ở K = 8 độ hụt AUC của WA gần biến mất: 82,4 so với 64,2.
- Bỏ trọng số staleness thì hại, nặng nhất với q8 (68,4).
- **Nên báo trung thực**:
  - Cấu hình cơ sở K = 4 được chọn từ bản hội nghị, không phải tối ưu. Mọi phán quyết khẳng định có điều kiện trên K = 4.
  - C2 không có arm permuted, nên chưa biết R1b có đứng ở K khác không.

**C3, sai số dự báo độ dài cửa sổ × margin:**
- WA vững với sai số σ đến 60 s: acc 84,7–86,7.
- Margin 20 % tốn khoảng 1,4 điểm acc và 10 điểm AUC. Margin 0–10 % tương đương nhau.

**C4, 14 ngày:**
- WA 88,9 hơn q8 87,9 (+1,0) và q4 88,4 (+0,5). AUC vẫn thấp hơn: 72,9 so với 83,9.
- permuted 81,6. Khoảng cách WA − perm còn lại 7,3 điểm.

**E2, thuật toán FL:**
- Với FedAvg và FedProx (đồng bộ), WA, WA-Pareto và q8 như nhau: acc khoảng 88,6–88,8, AUC khoảng 83.
- **Độ hụt AUC của WA chỉ xuất hiện với FedBuff (bất đồng bộ, K = 4).**

**E4, non-IID:**
- WA-Pareto có acc cao nhất ở mọi mức lệch nhãn: 85,0 (α = 0,1) đến 89,5 (IID).
- q8 có AUC cao nhất. Ở α = 0,1: WA 80,6, q8 77,5 (Δ +3,1, ns).

### 5.4 Model-fits-window (E5c, D; Hình 7; Bảng `tab_E5c`, `tab_D`)

**EuroSAT, 2,4 kbps (acc@7d):**

| Head | Không nén | WA prereg | WA Pareto |
|---|---|---|---|
| linear 5,1k (20,5 KB fp32) | 93,4 | 93,6 | 93,6 |
| MLP 19,4k | 71,5 | 92,9 | **94,0** |
| B-spline KAN 18,8k | 31,4 | 79,3 | 84,2 |
| QI-KAN 20,4k | 15,9 | 85,7 | 88,8 |
| MLP 80k | 10,3 | 35,9 | 42,7 |
| KAN 80k | 12,5 | 22,6 | 24,8 |
| QI-KAN 80k | 9,8 | 39,4 | 38,9 |

- Head 80k không cứu được kể cả khi nén.
- MLP 19,4k + WA-Pareto so với linear: acc +0,6 [0,3; 0,9] nhưng AUC −2,7.

**RESISC45, 2,4 kbps (acc@7d):**

| Head | Không nén | Nén tốt nhất |
|---|---|---|
| linear 23,1k (92 KB fp32, **không** lọt cửa sổ) | 54,8 | q4 80,0, WA-Pareto 79,8 |
| MLP 25,2k | 32,0 | q4 80,6 |
| QI-KAN 25,0k | 2,9 | WA-Pareto 58,2, q4 57,5 |

- Head 45 lớp không còn lọt cửa sổ, nên "model-fits-window" ở đây nghĩa là **phải nén**.
- Sau khi nén, linear và MLP đạt khoảng 80 %, cách trần tập trung (84,1 và 83,2) khoảng 3–4 điểm.

### 5.5 Họ head (E1, E1b, D-E1; Hình 10; Bảng `tab_E1`, `tab_E1b`)

**EuroSAT, tập trung, acc test:**

| Head | 19,5k | 80k | 320k |
|---|---|---|---|
| linear | 94,8 | | |
| MLP | 94,9 | 95,0 | 95,1 |
| B-spline KAN | 87,0 | 94,4 | 94,7 |
| QI-KAN | 89,6 | 92,8 | 93,2 |

**RESISC45, tập trung, acc test:**

| Head | 25k | 80k | 320k |
|---|---|---|---|
| linear | 84,1 | | |
| MLP | 83,2 | 83,7 | 84,6 |
| B-spline KAN | 53,4 | 78,6 | 83,6 |
| QI-KAN | 59,4 | 75,2 | 79,1 |

**E1b, quét siêu tham số ở 19,5k:**
- Learning rate {3e-4, 1e-3, 3e-3} không đổi thứ hạng: QI-KAN tốt nhất 89,7, KAN 87,7, MLP 95,0, linear 94,8.
- **n_freq của QI-KAN: 1 → 93,9; 3 (mặc định) → 89,6; 5 → 63,7; 8 → 21,1.**
  - Số tham số đã khớp lại theo ngân sách: 19.350, 20.362, 18.248 và 20.828 (Bảng `tab_E1c`).
  - Mọi run FL của QI-KAN dùng n_freq = 3. Chưa có run FL nào với n_freq = 1.
- Phát hiện âm tính của H2 (QI-KAN thua MLP) đứng vững, nhưng khoảng cách co từ 5,3 xuống 1,0 điểm khi n_freq = 1. Với n_freq = 1, QI-KAN gần như chỉ là một lớp đặc trưng sin/cos, nên phần "quantum-inspired" không đóng góp gì thêm.

---

## 6. Đề xuất câu chuyện cho bài journal

*(Đã chỉnh theo review ARS. Mục nào phụ thuộc wave 5 có ghi rõ.)*

**Đổi khung bài.** Review của Journal-Fit Reviewer kết luận rằng khung "chúng tôi đề xuất window-aware compression" sẽ bị desk-reject. Lý do: kiểm định primary R1a không xác nhận, và q4 cố định ngang WA ở cấu hình cơ sở. Khung đề xuất:

> **"When does knowing the contact window help? A preregistered, bit-reproducible study of update compression for federated learning over LEO constellations."**

Trong khung này WA chỉ là một chính sách giữa các baseline. "Quantum-inspired" không xuất hiện trong tiêu đề lẫn tuyên bố đóng góp.

**Đóng góp, theo thứ tự:**
1. **Harness mở và tất định** cùng giao thức có preregistration. Tái lập từng byte trong phạm vi đã kiểm (cùng model CPU, stack đã ghim).
2. **Bản đồ chế độ** (thăm dò, sinh giả thuyết).
   - Ngoài các chế độ liên lạc khan hiếm, một mức cố định chọn đúng (q4) là đủ.
   - WA chỉ có ích khi không mức cố định nào lọt phần lớn cửa sổ: rate thấp, ít trạm, uplink hẹp.
   - Trên thiết kế lỗi, WA phải trả giá về ổn định (AUC, last-24h) khi chạy với FedBuff K = 4.
   - **Phụ thuộc wave 5:** các chế độ này nặng top-k trên uplink nhất, nên bị lỗi EF ảnh hưởng nhiều nhất.
3. **Quy tắc model-fits-window** trên hai dataset.
   - Chọn head hoặc mức nén sao cho bản cập nhật *sau nén* lọt cửa sổ.
   - Ở RESISC45 ngay cả head linear cũng phải nén.
   - Bằng chứng cô lập nhất: MLP 19,4k không nén chỉ đạt 71,5 %, nén thì đạt 94,0 % (B3, E5c). H7 chỉ nên viết là "linear nhỏ thắng QI-KAN mặc định".
4. **Cái bẫy EF hai lần.** Khi server nén Δ so với bản sao đã theo dõi, EF phía server là thừa và gây phân kỳ với top-k. Kèm phân tích độ nhạy.
   - **Phải đối chiếu tài liệu trước khi nói là mới**: DoubleSqueeze, EF21-P và các phương pháp giữ bản sao trung tâm.
   - Kiểm qua sổ trích dẫn `de-xuat/citations-verified.md`.
5. **Kết quả âm tính** cho head kiểu KAN ở ngân sách khớp, kèm quét lr và n_freq.

**R1b và R2 viết là kiểm tra thao tác**, không viết là "giá trị của thông tin cửa sổ".
- Giá trị của thông tin = chính sách có thông tin tốt nhất − chính sách không có thông tin tốt nhất.
- Đại lượng này chỉ ước lượng được theo từng chế độ, và hiện đều là thăm dò.

**Dàn ý chi tiết:** xem `journal/OUTLINE.md`. Dàn ý này dựng bằng skill academic-paper ở chế độ outline, sau khi có wave 5.

**Ràng buộc chung:**
- Không dùng các chuỗi cấm: "quantum advantage/speedup/supremacy", "first", "outperforms SOTA", em-dash.
- Không viết phần tóm tắt và đóng góp về WA trước khi có Bảng `tab_A6`. Chuẩn bị văn bản cho cả hai kết cục.

---

## 7. Hạn chế

**Đã xử lý so với bản hội nghị:**
- seed không đồng đều;
- harness không tất định;
- chỉ một dataset;
- chưa giải thích được độ hụt AUC (nay có A2, C2, E2);
- giả định uplink 1:4 (nay có B2, H7);
- hình học cố định (nay có C1);
- horizon 7 ngày (nay có C4);
- sai số dự báo cửa sổ (nay có C3).

**Còn lại:**
1. **Tất định** mới kiểm trên một model CPU (Intel Xeon @ 2,20 GHz) với torch 2.11.0+cpu. Chưa có run AMD nào qua canary.
2. **Lỗi EF server.** Wave 5 cùng Amendment 6 đo lại các phán quyết dưới thiết kế đúng. Thiết kế gốc giữ làm bản ghi.
3. **Thiết kế "đúng" cũng có lựa chọn.**
   - EF client vẫn làm hại top-k trong FedBuff bất đồng bộ (69,6 so với 88,0 khi tắt EF).
   - Amendment 6 báo kèm so sánh với chế độ EF tốt nhất của từng baseline. Wave 5 chỉ có `ef=none` cho WA-Pareto, top-k và (từ A3) q8.
   - Việc chọn `ef=client` làm chuẩn được quyết định *sau* khi đã thấy A3.
4. **Một lịch pass duy nhất.** 16 seed dùng chung một lịch SGP4, nên suy diễn có điều kiện trên lịch đó. Các cú sụt đồng bộ trong ngày cuối chính là dấu hiệu.
   - Cách sửa: thêm nhân tố lịch, ví dụ 4 mốc bắt đầu × 4 seed.
5. **acc@7d là một thời điểm.** Kết luận có thể đổi theo cửa sổ đánh giá (H5: acc +3,3 nhưng last-24h −5,6).
   - Mọi tương phản khẳng định trong bài nên báo kèm last-24h và AUC.
   - Không chọn "người thắng" thăm dò chỉ bằng acc@7d.
6. **Mô phỏng liên kết đơn giản:** dung lượng = rate × (thời lượng − 10 s), không fading, không mất gói, không tranh chấp trạm. Với venue lý thuyết truyền thông đây là điểm yếu lớn.
7. **Đặc trưng đông lạnh** (ResNet18); chỉ huấn luyện head.
8. **FedBuff K = 4 không tối ưu** (C2). Mọi phán quyết có điều kiện trên K = 4.
9. **q4 cố định nằm ngoài family R1 định trước.** So sánh WA với q4 là thăm dò. Câu "WA thắng ở chế độ khan hiếm" cũng là thăm dò.
10. **Seed đã lộ ở bản hội nghị** (để kiểm tính held-out của H5 và H7):

| Thí nghiệm hội nghị | Arm | Seed đã thấy |
|---|---|---|
| E3 (+ E3b) | WA prereg, permuted, q8, top-k, none, oracle; ở 2,4 kbps | 0–7 ở 4 rate; 8–15 chỉ ở 2,4 kbps |
| E6 (thang mở rộng) | WA-Pareto, WA prereg, q4, permuted-Pareto, q2; ở 1,2 và 2,4 kbps | 0–4 |
| E5c (họ head) | linear, MLP, KAN, QI-KAN × {không nén, WA prereg}; tỉ số 1/4 | 0–7 |
| E2, E4 | WA, none, top-20 % | 0–4 |

Hệ quả cho seed kiểm định:
- **H5 (seed 5–15):** WA-Pareto chưa từng chạy ở các seed này, nên so sánh Pareto với prereg là held-out thật.
- **H7 (seed 8–15):** head linear chưa từng chạy ở seed 8–15. QI-KAN WA prereg ở 1/4 đã chạy (E3b), nhưng không được so với linear.
- Tỉ số 1/8, 1/2 và 1 chưa từng chạy ở hội nghị.

---

## 8. Danh mục hình và bảng (`journal/figures`, `journal/tables`)

| Tệp | Nội dung | Khổ |
|---|---|---|
| `fig01_harness` | Sơ đồ harness: TLE → SGP4 → lịch pass → dung lượng → scheduler/codec → FedBuff | toàn trang |
| `fig02_geometry` | (a) Độ dài pass Planet vs Walker; (b) CDF dung lượng uplink theo rate, kèm kích thước cập nhật | toàn trang |
| `fig03_time_by_rate` | Accuracy theo thời gian ở 4 rate, mean ± CI 95 %, n = 16 | toàn trang |
| `fig04_forest_R1` | Forest plot R1 (Δ WA − arm ở 3 chỉ số) | toàn trang |
| `fig05_mechanism` | (a) Thang nén A1; (b) tỉ lệ mức nén theo chiều; (c) top-k và WA khi bật/tắt EF | toàn trang |
| `fig06_regime_map` | (a) Chính sách × rate (B1); (b) tỉ số uplink (B2) | toàn trang |
| `fig07_model_fits_window` | Accuracy theo kích thước cập nhật, EuroSAT và RESISC45 | toàn trang |
| `fig08_robustness` | (a) margin × σ; (b) non-IID; (c) hình học; (d) FedBuff K và staleness | toàn trang |
| `fig09_horizon_14d` | Đường cong 14 ngày | một cột |
| `fig10_centralised_heads` | Họ head tập trung, hai dataset, và quét lr | toàn trang |
| `fig11_seed_spread` | Giá trị từng seed ở 2,4 kbps | một cột |
| `fig12_ef_correction` | Ba chế độ EF (both / client / none), EuroSAT và RESISC45 | toàn trang |

Có 23 bảng LaTeX (booktabs, `adjustbox`), cộng `macros.tex` cho số trong văn xuôi. Các bảng mới sau review:
- `tab_A6`: family hiệu chỉnh của Amendment 6.
- `tab_stability`: acc@7d / AUC / last-24h cho mọi bối cảnh mà văn xuôi dựa vào.
- `tab_E1c`: quét n_freq kèm số tham số.

`tab_confirmatory` nay có CI bootstrap, Hodges–Lehmann với CI chính xác, r_rb và các chỉ số phụ của H5.

`journal/results_book.pdf` (IEEEtran, 14 trang) gom mọi hình và bảng, kèm caption nháp tiếng Anh. Mở đầu sách là mục định nghĩa: quy ước chiều, công thức dung lượng, chỉ số, thống kê và phạm vi tất định.

Mọi caption của hình hoặc bảng thăm dò đều dán nhãn. Mọi hình và bảng có arm top-k đều có cảnh báo lỗi EF. Hình 3 chọn "mức cố định tốt nhất" trong *mọi* mức đã chạy, nên ở 1,2 và 2,4 kbps đó là 4-bit.

Mọi hình đều có PDF vector và PNG 300 dpi. Bảng màu an toàn cho người mù màu (validator của skill dataviz). Chữ 8 pt cho khổ cột 3,5 in và toàn trang 7,16 in.

---

## 9. Provenance và cách tái tạo

```
python scripts/merge_journal.py          # gộp results/j/_raw -> results/j/runs (kiểm canary, đếm độ phủ)
python scripts/run_stats_journal.py      # -> results/j/stats/{cells.csv, confirmatory.json, paired_explore.csv, sensitivity_F.json}
python scripts/build_tables_journal.py   # -> journal/tables/*.tex
python scripts/build_figures_journal.py  # -> journal/figures/*.{pdf,png}
cd journal && latexmk -pdf results_book.tex
python scripts/check_paper.py journal/results_book.tex journal/tables/*.tex   # cổng chuỗi cấm
```

- Mỗi notebook Kaggle (`hlongg28/p5-j-*`) nhúng mã nguồn kèm sha12 và commit, ghi trong `docs/RESULTS.md`, mục Journal.
- Mỗi run ghi `cfg_hash`, seed, model CPU và `curve_sha256`.
- Kết quả gộp nằm ở `results/j/runs/{metrics.csv, curves.csv.gz, determinism.csv, coverage.csv, manifests/}`.
- Commit chứa bản v1 (4.630 run): `8fdac67`. Wave 5 chạy từ commit này (`dirty=False`).
- Amendment 6 (quy tắc ánh xạ, trước output wave 5): commit `0195f5b`.

---

## 10. Review phương pháp (ARS academic-paper-reviewer, methodology-focus)

Toàn văn ở `journal/REVIEW_ARS.md`.

**Panel:** 2 ghế (Journal-Fit Reviewer và Methodology Reviewer). Mỗi ghế chạy trong một ngữ cảnh mới và cam kết tiêu chí chấm trước khi thấy bài. Bộ kiểm hợp đồng ARS đều PASS.

**Quyết định cơ học:** **major revision**.
- D1 (phương pháp) bị chấm block, loại sửa được: lỗi đã công bố nhưng các kết quả bị ảnh hưởng chưa được chạy lại hay lượng hoá.
- D2 (trình bày) bị chấm block, vì một số phát biểu không truy được về bảng hoặc hình.

**Những gì đã sửa ngay:**

| Phát hiện | Nguồn | Đã làm |
|---|---|---|
| Phán quyết khẳng định dựa trên bản lỗi; phần hiệu chỉnh chỉ là thăm dò | Methodology W1 | Amendment 6 trước output wave 5; Bảng `tab_A6` |
| Lỗi thổi phồng chính acc của WA, nhưng văn bản không nói | Methodology W2 | Sửa mục 0, mục 4, tóm tắt của results book |
| R1b/R2 là kiểm tra thao tác, không phải giá trị thông tin | Methodology W4 | Sửa mục 3.1 và mục 6 |
| Bản đồ chế độ ghép hậu nghiệm | Methodology W5 | Dán nhãn sinh giả thuyết (mục 5, mục 6) |
| H7 không cô lập "lọt cửa sổ" | Methodology W6 | Sửa câu chữ (mục 3.4) |
| Một lịch pass; acc@7d là một thời điểm; K = 4 | Methodology W7, W8, W15 | Ghi vào hạn chế; `tab_stability` |
| Phạm vi tất định | Methodology W9, Journal-Fit W14 | Sửa caption và mục 2 (tên phiên bản) |
| Seed hội nghị đã lộ | Methodology W11 | Bảng ở mục 7 |
| Estimand/quy ước kiểm định; ± không định nghĩa | Methodology W12–W13, Journal-Fit W5–W6 | Hodges–Lehmann + CI chính xác; ± định nghĩa ở mọi caption |
| Cờ exploratory sai trong `paired_explore.csv` | Methodology W14 | Sửa mã |
| AUC/last-24h vắng khỏi bảng | Journal-Fit W1–W2 | `tab_stability`; H5 phụ trong `tab_confirmatory`; q4 trong Hình 6b |
| "Best fixed" sai ở Hình 3 | Journal-Fit W3 | Vẽ lại với mọi mức cố định (4-bit) |
| Bôi đậm top-k trong `tab_R1` | Journal-Fit W4 | Bỏ đậm, thêm dấu † và cảnh báo ở mọi bảng có top-k |
| Nhãn exploratory thiếu; thứ tự sách | Journal-Fit W7, W12 | Đã dán nhãn; mục "Setting" lên đầu; thêm `tab_E3` |
| Màu duy nhất phân biệt mức nén | Journal-Fit W9 | Gạch chéo cho top-k ở Hình 5b |
| Hình 9 khó đọc; Hình 10b thiếu nhãn | Journal-Fit W10 | Làm trơn 6 h; thêm tick |
| Hàng n_freq lệch cột | Journal-Fit W11 | Bảng riêng `tab_E1c` |
| Số run không khớp phép nhân | Journal-Fit W13 | Đối soát ở mục 2 |
| Định nghĩa AUC; quy ước chiều | Journal-Fit W15 | Mục định nghĩa ở đầu results book |
| Khung "phương pháp" không được bằng chứng ủng hộ | Journal-Fit W16 | Đổi tiêu đề sách; khung mới ở mục 6 |

**Còn mở, cần thầy hoặc bạn quyết** (đều cần thêm run):
- (a) Một **wave 6 khẳng định** trên seed mới 16–31, dưới thiết kế đúng: lặp lại R1b, R2, H5 và kiểm định định trước bản đồ chế độ (1 trạm, 2 trạm, 1,2 kbps, uplink 1/8; WA so với q4, q8 và top-k ở chế độ EF tốt nhất).
- (b) **Nhân tố lịch pass**: nhiều mốc bắt đầu.
- (c) **QI-KAN n_freq = 1 trong FL**, và arm permuted ở K = 2 và K = 8.

**Phụ lục tư vấn:**
- Kiểm phát biểu của reviewer so với bài: 3/33 phát hiện bị mâu thuẫn một phần.
  - H7 ở tỉ số 1 không dùng top-k.
  - B3 có MLP.
  - AUC của H5 có trong bảng khẳng định.
  - Cả ba không đổi kết luận chính.
- Kiểm từ viết tắt: các từ viết tắt cần định nghĩa ở lần dùng đầu trong bài (WA, EF, AUC, KAN, TLE, SGP4, …).
