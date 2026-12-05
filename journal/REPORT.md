# Paper #5: cập nhật kết quả khi chạy 16 seed + ablation, và trade-off của phương pháp

*Window-aware compression cho federated learning qua chòm vệ tinh LEO.*
Phiên bản 2.0 · 05/12/2026 · 5.782 dòng kết quả. Đã gộp đủ 6 lượt chạy, gồm wave 5 (hiệu chỉnh EF) và wave 6 (kiểm định trên seed mới).

**Bài hội nghị giữ nguyên phần cũ** (tag `conference-final`) và có thêm **Mục 7** "Extended Evaluation: 16 Seeds, Ablations and Trade-offs" tóm tắt báo cáo này (`paper-overleaf.zip`). Báo cáo này trả lời hai câu hỏi:
1. Chạy lại với 16 seed và thêm ablation thì kết quả thay đổi thế nào?
2. Trade-off của phương pháp là gì?

**Cách đọc số:**
- Accuracy tính theo %, là trung bình qua 16 seed.
- Δ là hiệu trung bình ghép cặp theo seed, đơn vị là điểm phần trăm.
- [a; b] là khoảng tin cậy bootstrap 95 % theo seed (2.000 lần lấy mẫu).
- Kiểm định: Wilcoxon signed-rank hai phía, ghép cặp theo seed, hiệu chỉnh Holm trong từng family đã khai báo trước.
- AUC là diện tích dưới đường accuracy theo thời gian, chuẩn hoá về 0–100. Nó đo tốc độ học và độ ổn định suốt cả 7 ngày.
- last-24h là accuracy trung bình trong 24 giờ cuối.
- WA = scheduler theo cửa sổ (window-aware). q8, q4 = lượng tử dày 8-bit, 4-bit cố định. top-k = gửi k % tọa độ lớn nhất. EF = error feedback.

---

## 0. Tóm tắt

**Ba điều chính:**

1. **Phán quyết chính của bài hội nghị đứng vững và còn rõ hơn.** WA không thắng một mức nén cố định chọn tốt.
   - Riêng con số "WA thắng +1,52 điểm ở ngày 7, p_Holm = 0,044" **không lặp lại được**. Với 16 seed trên harness tất định: Δ = +0,65 [−0,65; +2,0], p_Holm = 0,43.
   - Phần thua về AUC (khoảng −18 điểm) thì lặp lại gần như y hệt.
2. **Trade-off cốt lõi:** WA về đích ngang các mức khác nhưng học chậm hơn hẳn, và cái giá đó nằm ở việc nén thưa (top-k) trên uplink.
   - Một mức dense 4-bit cố định (q4) cho cùng accuracy cuối mà học nhanh hơn.
   - Kiểm định định trước trên seed mới 16–31 **không tìm thấy vùng liên kết nào** mà biết trước cửa sổ đem lại lợi ích.
3. **"Model-fits-window" vẫn là bài học có ích nhất**, nhưng nói cho đúng là: *bản cập nhật sau khi nén* phải lọt cửa sổ.
   - Lỗi EF phía server có từ bản hội nghị. Bài hội nghị đã công bố lỗi này ở mục 7; chiến dịch này đo được nó ảnh hưởng tới đâu (mục 4).

**Đối chiếu từng kết luận của bài hội nghị:**

| Bài hội nghị nói | 16 seed + ablation cho thấy | Nhãn |
|---|---|---|
| H1a không xác nhận: WA không qua ngưỡng so với q8 (§6.1) | R1a: +0,65 [−0,65; +2,0], p_Holm = 0,43; AUC −18,1; last-24h −5,8. Cả ba điều kiện đều trượt | **GIỮ** (còn rõ hơn) |
| WA thắng q8 ở acc@7d: +1,52, p_Holm = 0,044 (tóm tắt, §6.1) | Không lặp lại: +0,65, p_Holm = 0,43. Với thiết kế EF đúng, WA còn thấp hơn q8 4,4 điểm | **BỊ BÁC** |
| WA thua q8 về AUC: −18,11 | −18,1 [−19,0; −17,1] | **GIỮ** |
| Cơ chế có thật: WA thắng đối chứng hoán vị lịch trên cả 3 chỉ số (+9,67 / +3,29 / +2,72, §6.2) | Với thiết kế gốc: +6,6 / +3,4 / +3,5. Với EF đúng: acc@7d +6,3 nhưng AUC **−2,8**. Trên seed mới: acc@7d +11,4 (xác nhận), AUC −0,7 (không khác) | **ĐỔI**: chỉ còn đúng ở acc@7d. Nên đọc là kiểm tra thao tác, không phải bằng chứng thông tin cửa sổ có giá trị |
| Head linear 5.130 tham số đạt 93,70 %, "cao hơn mọi scheduler và mọi head lớn hơn" (§6.3) | Linear không nén 93,4, có WA 93,6. MLP 19,5k với thang Pareto đạt 94,0: +0,6 acc nhưng **−2,1 AUC**. Trên RESISC45 head linear không lọt cửa sổ, phải nén | **GIỮ ý, ĐỔI câu chữ**: "bản cập nhật sau nén phải lọt cửa sổ" |
| QI-KAN thua MLP: 89,44 so với 95,06 (§6.4) | 89,6 so với 94,9. Với n_freq = 1, QI-KAN lên 93,9 | **GIỮ**, kèm lưu ý siêu tham số |
| Dấu lợi thế của WA giữ ở cả 5 mức lệch nhãn, nhưng so với baseline yếu (§6.5) | Thang Pareto có acc cao nhất ở mọi mức lệch. So với q8 ở α = 0,1: +3,1 [−0,8; +7,6], không có ý nghĩa | **GIỮ** (bài đã nói baseline yếu) |
| Thang mở rộng (§6.6): q4 tốt và ổn định nhất ở 2,4 kbps; ở 1,2 kbps thang prereg tốt hơn | 2,4 kbps: q4 88,7 ngang WA-Pareto 88,8 (giữ). 1,2 kbps: với EF đúng, WA prereg chỉ còn 55,3, kém q4 (83,4) và top-5 % (87,7) | **GIỮ** ở 2,4 kbps; **BỊ BÁC** ở 1,2 kbps, đó là sản phẩm của lỗi EF |
| top-k phân kỳ muộn là do residual EF phía server cộng hai lần (chú thích Hình 2, §7) | A3 xác nhận: top-20 % đạt 11,0 khi EF cả hai phía và 88,0 khi tắt EF. Lỗi còn **thổi phồng chính WA 5,1 điểm** | **GIỮ**, và nay đã định lượng |
| WA chịu được sai số dự báo tới 30 s, giảm ở 60 s (80,81); margin 10 % gỡ lại được (§6.2) | Với 16 seed, WA nằm trong 83,6–86,7 ở mọi σ ≤ 60 s và margin 0–20 %. Margin 20 % tốn 1,4 acc và 9,9 AUC | **ĐỔI**: không thấy suy giảm ở 60 s; không cần margin |
| Sàn nhiễu 2σ = 5,60 (8 seed, §5) | 2σ = 4,3 (16 seed) | Cập nhật |
| Tái lập được trên cùng loại máy, chưa bit-for-bit giữa các máy (§7) | Bit-identical giữa các notebook cùng model CPU dưới stack đã ghim: 8 job chạy hai lần, 0 lệch | Đã xử lý (trong phạm vi một model CPU) |

**Mọi kiểm định khẳng định** (đều định trước, commit trước khi có output):

| Family | Kiểm định | Kết quả chính | Phán quyết |
|---|---|---|---|
| Amendment 4 (thiết kế gốc, seed 0–15) | R1a: WA > q8 | +0,65, p_Holm = 0,43; AUC −18,1 | không xác nhận |
| | R1b: WA > hoán vị | +6,6 [3,8; 9,2], p_Holm = 8,5e-4 | xác nhận (kiểm tra thao tác) |
| | R2: WA > hoán vị, RESISC45 | +13,1 và +14,0 (hai thang), p_Holm = 6,1e-5 | xác nhận |
| | H5: Pareto > prereg về AUC (seed 5–15) | AUC +9,2, p_Holm = 0,003; last-24h −5,6 | xác nhận, kèm giá về ổn định |
| | H7: linear > QI-KAN nén tốt nhất, 4 tỉ số uplink (seed 8–15) | +4,9 đến +6,7, p_Holm = 0,031 | xác nhận |
| Amendment 6 (EF đúng, seed 0–15) | R1b-c, R2-c, R2x-c, H5-c, H7-c | +6,3 / +15,5 / +20,7 / AUC +14,8 / +4,8 | **cả 5 GIỮ** |
| Amendment 7, A7-1 (EF đúng, seed mới 16–31) | R1b-r, R2-r, H5-r | +11,4 / +13,5 / AUC +13,9 | **cả 3 xác nhận** |
| Amendment 7, A7-2 (EF đúng, seed mới) | WA > q4 ở 4 vùng ít liên lạc: 1 trạm, 2 trạm, 1,2 kbps, uplink 1/8 | Không vùng nào qua. WA prereg kém q4 −20,5 (1,2 kbps) và −31,1 (1/8) | **không vùng nào cho thấy giá trị** |

---

## 1. Trade-off của phương pháp

Mỗi mục gồm: trade-off là gì, số liệu, bảng/hình nguồn, và nên chọn gì. Các mục 1.3–1.7 phần lớn là thăm dò; chỗ nào có kiểm định khẳng định thì ghi rõ.

### 1.1 Accuracy cuối với tốc độ học và độ ổn định
*(Bảng `tab_R1`, `tab_stability`, `tab_F1`; Hình 3, 4)*

WA về đích ngang các mức khác nhưng đi chậm hơn nhiều suốt 7 ngày. Ở 2,4 kbps:

| So sánh | acc@7d | AUC | last-24h |
|---|---|---|---|
| WA prereg − q8 (thiết kế gốc) | +0,65 [−0,65; +2,0] | **−18,1** | **−5,8** |
| WA Pareto − q4 (thiết kế gốc) | +0,1 [−0,4; +0,5] | **−10,2** | |
| WA prereg − q4 (EF đúng) | **−8,2** (80,6 so với 88,8) | 66,4 so với 82,8 | |

- **Nguồn của cái giá** (ablation A2): chạy WA chỉ trên uplink thì acc 88,4, AUC 64,8; chỉ trên downlink thì acc 83,0, AUC 82,5.
  - Khi uplink gửi mô hình toàn cục ở dạng top-k, vệ tinh huấn luyện trên một mô hình thiếu, và bản cập nhật kế tiếp được tính từ mô hình thiếu đó.
- **Cái giá chỉ xuất hiện với FedBuff bất đồng bộ.** Với FedAvg và FedProx đồng bộ, WA, WA-Pareto và q8 như nhau: acc 88,6–88,8, AUC 83,0–83,5 (E2).
- **Kéo dài lên 14 ngày** thì khoảng cách acc khép lại: WA 88,9, q4 88,4, q8 87,9. Nhưng AUC vẫn chênh: 72,9 so với 84,9 (q4).
- **Nên chọn:** nếu đánh giá theo cả quá trình chứ không chỉ một thời điểm, chọn q4 cố định.
  - Kết luận của bài phụ thuộc chỉ số được chọn. Bài hội nghị đã khai báo trước cả acc@7d lẫn AUC, nhờ vậy sự bất đồng này báo cáo được.

### 1.2 Độ trung thực của thang nén, số byte và độ ổn định
*(Bảng `tab_A1`, `tab_A6`, `tab_A7`; Hình 5a)*

- Ở 2,4 kbps, **mọi thang có mức dense 4-bit đều đạt khoảng 88,8**:
  - thang dense (none, q8, q4, q2): 88,8 / AUC 76,4;
  - thang "q4 hoặc bỏ lượt": 88,8 / AUC 82,1, gần như trùng q4 cố định (88,7 / AUC 83,3);
  - q2 phá mô hình (11,2).
- **Thang Pareto** (thêm q4, bỏ top-20 %) so với thang prereg, tính theo AUC:
  - +9,2 trên thiết kế gốc (H5);
  - +14,8 với EF đúng (A6);
  - +13,9 trên seed mới (A7-1).
- Trên thiết kế gốc, Pareto phải trả giá ở last-24h (−5,6), do có những cú sụt đồng bộ ở cuối. **Với EF đúng thì cái giá này biến mất**: last-24h +6,5 (A6), +5,7 (A7).
- **Nên chọn:** dense 4-bit là điểm cân bằng giữa byte và độ chính xác. top-k trên uplink làm chậm quá trình học. Xuống 2-bit thì mất mô hình.

### 1.3 Thông tin cửa sổ với sự đơn giản
*(Bảng `tab_B1`–`tab_B3`, `tab_F1`, `tab_A7`; Hình 6)*

Định nghĩa: **giá trị của thông tin cửa sổ** = chính sách *có* thông tin tốt nhất − chính sách *không có* thông tin tốt nhất.

Đối chứng hoán vị **không** đo đại lượng này. Nó đo cái hại khi đưa cho scheduler cửa sổ *sai*, nên chỉ là một kiểm tra thao tác: scheduler có đọc đầu vào của nó.

- **Liên kết rộng thì thông tin cửa sổ vô giá trị.**
  - Từ 3,6 kbps trở lên, mọi chính sách nén đạt 88,3–88,9.
  - Tỉ số uplink 1/2 và 1: 88,4–88,7.
  - Chòm Walker (pass dài, đều): mọi arm như nhau.
- **Vùng ít liên lạc, thăm dò trên thiết kế gốc**, từng gợi ý WA có ích:
  - 1 trạm: WA − q4 = +7,4 [1,9; 13,2];
  - 1,2 kbps: +3,7, nhưng AUC −26,2;
  - uplink 1/8: +2,2, nhưng AUC −28,0.
- **Với EF đúng, các lợi thế đó biến mất** (F1, seed 0–15):
  - 1,2 kbps: WA prereg 55,3; WA Pareto 80,3; q4 83,4; top-5 % 87,7; top-20 % 86,9. Đối chứng hoán vị (86,3) còn hơn WA 31,0 điểm.
  - 1 trạm: WA 61,1; q4 63,3; top-20 % **83,3** (AUC 80,1 so với 42,5 của q4).
- **Kiểm định định trước trên seed mới** (A7-2, Holm m = 8): **không vùng nào qua**.

  | Vùng | WA prereg − q4 | WA Pareto − q4 |
  |---|---|---|
  | 1 trạm | −1,1 [−5,9; +4,5] | −0,3 [−4,7; +4,0] |
  | 2 trạm | −2,4 [−6,3; +2,1] | −6,1 [−11,4; −1,1] |
  | 1,2 kbps | **−20,5** [−29,8; −11,9], p_Holm = 0,003 | −6,0 [−12,3; −0,7] |
  | uplink 1/8 | **−31,1** [−41,2; −21,4], p_Holm = 2,4e-4 | **−4,6** [−7,5; −1,9], p_Holm = 0,038 |

- **WA dùng thông tin, nhưng thông tin đó không làm nó học nhanh hơn.** Trên seed mới: WA − hoán vị = +11,4 ở acc@7d, nhưng AUC chỉ −0,7 [−2,2; +0,8]. Trên RESISC45, đối chứng hoán vị còn hơn WA 8,6 điểm AUC.
- **Nên chọn:** một mức nén cố định. Ở vùng ít liên lạc, một mức top-k cố định (không có WA) là tốt nhất trong những gì đã chạy.
  - Lưu ý: A7-2 so với q4 vì q4 là chính sách không thông tin mạnh nhất trên seed 0–15 lúc Amendment 7 được viết. Dưới EF đúng, top-k còn mạnh hơn, nên giá trị thật của thông tin cửa sổ ở các vùng đó có lẽ còn thấp hơn bảng trên.

### 1.4 Cỡ mô hình, việc lọt cửa sổ và năng lực của head
*(Bảng `tab_E5c`, `tab_stability`, `tab_B2`, `tab_B3`, `tab_D`; Hình 7)*

| Head, EuroSAT 2,4 kbps | fp32 | Không nén | WA Pareto | AUC | last-24h |
|---|---|---|---|---|---|
| Linear 5,1k | 20,5 KB (lọt cửa sổ uplink median 25,6 KiB) | 93,4 | 93,6 | 91,5 (không nén) | 93,0 |
| MLP 19,4k | 77,5 KB (không lọt) | 71,5 | **94,0** | 89,4 (Pareto) | 91,8 |
| Head 80k (MLP, KAN, QI-KAN) | 320 KB | ≤ 12,5 | tốt nhất 42,7 | | |

- **Trade-off:** MLP nén ăn linear +0,6 [0,3; 0,9] ở acc@7d, nhưng thua 2,1 [1,9; 2,4] điểm AUC và 1,2 điểm last-24h.
- **Linear chỉ thắng khi nó còn lọt cửa sổ:**
  - từ 1,8 kbps trở lên linear không nén đạt 93,4–93,8, nhưng ở 1,2 kbps chỉ còn 76,9;
  - ở uplink 1/8 (cửa sổ median 12,8 KiB) linear fp32 rơi xuống 76,3.
  - MLP + Pareto thì giữ 93,0–94,1 ở mọi rate.
- **RESISC45 (45 lớp):** head linear có 23.085 tham số, tức 92,4 KB, không lọt cửa sổ. Không nén chỉ đạt 54,8; nén q4 thì 80,0. MLP từ 32,0 lên 80,6 khi nén. Cả hai cách trần tập trung (84,1 và 83,2) khoảng 3–4 điểm.
- **H7** (linear > QI-KAN nén tốt nhất) xác nhận ở cả 4 tỉ số, và giữ được với EF đúng (+4,8). Nhưng khoảng cách gần bằng khoảng cách tập trung (94,8 so với 89,6), nên H7 phần lớn đo **năng lực của head**, không đo riêng việc lọt cửa sổ.
- **Nên chọn:** chọn head và mức nén sao cho *bản cập nhật sau nén* lọt phần lớn cửa sổ mà vẫn giữ gần đủ accuracy tập trung. Mô hình nhỏ nhất không tự động là tốt nhất.

### 1.5 Đặt error feedback ở đâu
*(Bảng `tab_A3`, `tab_F1`, `tab_F2`; Hình 5c, 12)*

acc@7d ở 2,4 kbps, n = 16:

| Arm | EF cả hai phía (lỗi) | Chỉ client (đúng) | Tắt EF |
|---|---|---|---|
| top-20 % 8-bit | 11,0 | 69,6 (s.d. 18,4) | **88,0** (AUC 85,2) |
| top-5 % 4-bit | 24,2 | 87,9 | 85,5 |
| WA prereg | 85,7 (s.d. 2,2) | 80,6 (s.d. 7,0) | 80,0 |
| WA Pareto | 88,8 | 88,6 | 88,4 |
| q8 | 85,0 | 85,0 | 84,9 |

- **Lỗi:** server nén Δ = g − (bản sao mô hình mà vệ tinh đang giữ). Phần chưa gửi ở lượt trước đã nằm sẵn trong Δ, và residual EF phía server cộng nó thêm lần nữa.
  - Kiểm chứng riêng bước uplink: sau 40 lượt, sai số tương đối của bản sao là 126 với top-20 % (0,035 khi tắt EF server) và 245 với top-5 % (0,083). Với q8 chỉ 0,001.
- **Lỗi thổi phồng chính WA:** +5,1 [2,5; 8,5] điểm acc@7d, độ lệch chuẩn qua seed từ 7,0 giảm xuống 2,2. Ở 2,4 kbps, WA gửi 23 % số lượt uplink bằng top-k.
- **Ngay cả EF client đúng cũng hại top-k trong buffer bất đồng bộ, và càng hại khi rate càng cao.** top-20 % với EF client: 86,9 (1,2 kbps), 69,6 (2,4), 41,3 (9,6). Không EF: 88,2, 88,0, 87,9.
  - Giả thuyết (chưa kiểm): residual tích luỹ trên mô hình cũ bị cộng vào bản cập nhật tính từ mô hình mới hơn.
- **Nên chọn:** nếu server đã theo dõi bản sao của từng vệ tinh thì không giữ residual phía server. Đây là cùng một cơ chế, giữ cả hai là đếm hai lần.
  - Trong FedBuff bất đồng bộ, top-k không EF là lựa chọn vững nhất trong các lựa chọn đã thử.

### 1.6 Kích thước buffer K và trọng số staleness
*(Bảng `tab_C`; Hình 8d)*

| FedBuff | WA prereg | WA Pareto | q8 |
|---|---|---|---|
| K = 2 | 88,9 / AUC 64,3 | 89,2 / 67,8 | 87,9 / 67,9 |
| K = 4 (cấu hình cơ sở, lấy từ bài hội nghị) | 85,7 / 64,2 | 88,8 / 73,1 | 85,0 / 82,3 |
| K = 8 | 88,1 / **82,4** | 88,6 / 84,9 | 88,7 / 84,9 |
| bỏ trọng số staleness | 81,6 / 60,4 | 86,7 / 63,4 | **68,4** / 61,7 |

- **K nhỏ:** acc cuối cao hơn nhưng AUC thấp. **K = 8** gần như xoá độ hụt AUC của WA.
- Trọng số staleness 1/√(1+τ) là cần thiết, nhất là với q8.
- **Nên chọn:** K = 8 ở cấu hình này. **Mọi phán quyết khẳng định đều có điều kiện trên K = 4**, và chưa có arm hoán vị ở K = 2 hay K = 8.

### 1.7 Sai số dự báo cửa sổ và safety margin
*(Bảng `tab_C3`; Hình 8a)*

- Thêm sai số Gauss σ ≤ 60 s vào độ dài pass thật (scheduler vẫn thấy dự báo SGP4): WA nằm trong 83,6–86,7 ở mọi margin 0–20 %.
- Margin 20 % tốn 1,4 [−3,2; +0,2] điểm acc và 9,9 [8,6; 11,4] điểm AUC.
- **Nên chọn:** không cần margin ở mức sai số đã thử. Bài hội nghị ghi "giảm ở 60 s, margin 10 % gỡ lại"; với 16 seed điều đó không lặp lại.

### 1.8 Chi phí để có các kết quả trên

- 5.782 dòng kết quả: 292 cấu hình × 16 seed, cộng wave 5 (672 run) và wave 6 (480 run).
- Khoảng 922 CPU-giờ trên Kaggle (tối đa 5 notebook song song). GPU chỉ dùng 397 s, để trích đặc trưng RESISC45.
- Kết quả thu được: bỏ được một con số có ý nghĩa không lặp lại được (+1,52, p = 0,044), phát hiện và định lượng lỗi EF, bác được giả thuyết "WA có ích ở vùng ít liên lạc" trước khi nó vào bài, và có dataset thứ hai.

---

## 2. Thiết kế chiến dịch và tái lập

- **Cấu hình cơ sở:**
  - head QI-KAN 19,5k tham số trên đặc trưng ResNet18 đông lạnh, EuroSAT;
  - 20 vệ tinh Planet Flock từ TLE thật, 4 trạm mặt đất, mặt nạ 10°, 7 ngày, SGP4;
  - FedBuff K = 4, Dirichlet α = 0,5;
  - downlink 2,4 kbps, uplink = downlink/4, overhead 10 s mỗi pass.
- **Các lượt chạy:**

  | Lượt | Nội dung | Số run | Code |
  |---|---|---|---|
  | W0 | cổng tất định | 3 cấu hình × 2 seed | |
  | 1–4 | toàn bộ lưới Amendment 4 | 289 cấu hình × 16 seed = 4.624 | |
  | 5 | độ nhạy EF (Amendment 5): `ef=client` và `ef=none`, seed 0–15 | 672 | commit `8fdac67`, gộp ở `e3de964` |
  | 6 | khẳng định trên seed mới 16–31, `ef=client` (Amendment 7) | 480 | commit `e45c99a`, gộp ở `f6a30ca` |

- **Ablation:**
  - A1–A3: cơ chế (thành phần thang, WA theo từng chiều, EF);
  - B1–B3: chế độ liên kết (rate, tỉ số uplink, head theo rate);
  - C1–C4: hình học (Walker, số trạm), FedBuff K và staleness, sai số dự báo × margin, 14 ngày;
  - D: RESISC45;
  - E1b: quét learning rate và n_freq;
  - E2: thuật toán FL;
  - E4: non-IID;
  - E5c: họ head;
  - F1/F2: độ nhạy EF;
  - G1/G2: seed mới.
- **Seed điều khiển:** phân hoạch dữ liệu, khởi tạo và thứ tự SGD. **Mọi seed dùng chung một lịch pass SGP4**, nên suy diễn có điều kiện trên lịch đó (mục 8).
- **Tất định:**
  - `src/determinism.py`: `MKL_CBWR=COMPATIBLE,STRICT`, ATen và oneDNN giới hạn ở AVX2, tắt mkldnn, 1 thread, mỗi run một process mới.
  - Mỗi notebook chạy một run tham chiếu (canary) trước, và tự huỷ nếu hash đường cong lệch tham chiếu.
  - 8 job được chạy hai lần, 0 lệch. Mọi dòng kết quả đều từ một model CPU (Intel Xeon @ 2,20 GHz, torch 2.11.0+cpu).
  - **Tất định chéo hãng CPU chưa được chứng minh.** Một notebook AMD đã lệch trước khi áp dụng việc ghim.
  - Bản hội nghị, cùng commit/config/seed, từng lệch tới 1,3 điểm acc@7d giữa máy AVX2 và AVX-512.
- **Preregistration** (`docs/preregistration.md`):
  - Amendment 4 (30/11): commit trước mọi run.
  - Amendment 5 (02/12): ghi lỗi EF, trước wave 5.
  - Amendment 6 (commit `0195f5b`, 02/12 17:15): quy tắc GIỮ / HẠ MỨC / RÚT, commit khi wave 5 còn đang chạy và chưa tải output nào.
  - Amendment 7 (commit `e45c99a`, 02/12 19:15): kiểm định trên seed mới, commit trước khi đẩy wave 6 và trước khi có output wave 5.

---

## 3. Kết quả khẳng định trên thiết kế gốc (Amendment 4)

### 3.1 R1: lặp lại H1 ở 2,4 kbps (Bảng `tab_R1`, `tab_confirmatory`; Hình 3, 4)

WA thang prereg đạt **85,7 %**. Mức cố định tốt nhất trong family định trước là q8 với 85,0 %.

| WA − arm | acc@7d | AUC | last-24h |
|---|---|---|---|
| hoán vị | **+6,6** [3,8; 9,2] | **+3,4** [2,4; 4,5] | **+3,5** [1,6; 5,7] |
| q8 (cố định tốt nhất) | +0,65 [−0,65; 2,0], ns | **−18,1** [−19,0; −17,1] | **−5,8** [−7,1; −4,3] |
| không nén | +69,7 | +48,4 | +63,7 |
| top-20 / 10 / 5 / 2 % | +60 đến +75 | +31 đến +45 | +53 đến +68 |

- **R1a không xác nhận.** Cả ba điều kiện đều trượt: primary không có ý nghĩa, AUC ngược chiều và có ý nghĩa, Δ nhỏ hơn 2σ = 4,3.
- **R1b xác nhận**, đọc là kiểm tra thao tác (mục 1.3).
- Oracle (biết trước độ dài cửa sổ) trùng WA từng bit, vì không có nhiễu dự báo nên dự báo SGP4 chính là oracle. Oracle chỉ là kiểm tra nhất quán.
- **Cảnh báo:** các Δ rất lớn so với top-k là sản phẩm của lỗi EF (mục 4), không phải bằng chứng cho WA.

### 3.2 R2: cơ chế trên RESISC45 (Bảng `tab_D`)

QI-KAN khoảng 25k, 45 lớp, 2,4 kbps:

| Arm | acc@7d |
|---|---|
| WA prereg | 52,3 |
| hoán vị | 39,2 |
| WA Pareto | 58,2 |
| hoán vị Pareto | 44,3 |

Cả hai so sánh đạt ngưỡng: Δ = +13,1 và +14,0, cả 16 seed cùng chiều. Hiệu ứng lớn hơn EuroSAT.

### 3.3 H5: thang Pareto (Bảng `tab_A1`)

Seed held-out 5–15:

| Chỉ số | Δ (Pareto − prereg) | p_Holm |
|---|---|---|
| AUC (primary) | **+9,2** [7,8; 10,8] | 0,003 |
| acc@7d | +3,3 [2,4; 4,2] | 0,003 |
| last-24h | **−5,6** [−7,5; −3,8] | 0,003 |

Trên thiết kế gốc, Pareto có những cú sụt sâu và đồng bộ trong ngày cuối. Với EF đúng thì không còn (mục 4).

### 3.4 H7: linear so với QI-KAN khi bỏ giả định uplink 1:4 (Bảng `tab_B2`; Hình 6b, 7)

Arm tốt nhất chọn trên seed 0–7, kiểm định trên seed 8–15 (n = 8):

| Tỉ số uplink | Linear tốt nhất | QI-KAN nén tốt nhất | Δ kiểm định |
|---|---|---|---|
| 1/8 | WA-Pareto 93,6 | WA prereg 86,5 | +6,7 [5,6; 7,8] |
| 1/4 | WA-Pareto 93,6 | q4 88,7 | +4,9 [4,4; 5,4] |
| 1/2 | không nén 93,7 | WA-Pareto 88,5 | +5,5 [5,1; 5,9] |
| 1 | không nén 93,6 | q8 88,6 | +5,1 [4,5; 5,5] |

- Cả 4 tỉ số đều xác nhận, với p_Holm = 0,031. Đây là giá trị nhỏ nhất đạt được khi n = 8 và có 4 phép thử.
- Không có điểm giao cắt. Ở 1/8, linear fp32 không còn lọt cửa sổ, nên arm linear tốt nhất là bản nén.

---

## 4. Lỗi EF phía server và phân tích độ nhạy (Amendment 5, 6)

Cơ chế lỗi và bảng ba chế độ EF ở mục 1.5. Mã: `src/fed/sim.py`, bước UP. Test: `tests/test_journal.py::test_server_ef_double_counts_residual_amendment5`.

**Không sửa mặc định `ef=both`**, để các run cũ vẫn tái lập được. Mọi so sánh hiệu chỉnh nằm ở nhóm F1/F2 và các family A6/A7.

**Amendment 6: các kiểm định khẳng định tính lại dưới EF đúng (seed 0–15, Holm m = 5).** Bảng `tab_A6`:

| Mã | Phát biểu | Δ [CI] | p_Holm | Phán quyết |
|---|---|---|---|---|
| R1b-c | EuroSAT: WA > hoán vị, acc@7d | +6,3 [2,0; 11,4] | 0,029 | GIỮ |
| R2-c | RESISC45: WA > hoán vị | +15,5 [7,6; 23,0] | 0,008 | GIỮ |
| R2x-c | RESISC45: WA Pareto > hoán vị prereg | +20,7 [14,0; 27,5] | 3,1e-4 | GIỮ |
| H5-c | Pareto > prereg, AUC | +14,8 [13,9; 15,9] | 0,004 | GIỮ |
| H7-c | uplink 1/4: linear > QI-KAN tốt nhất | +4,8 [3,9; 5,6] | 0,016 | GIỮ |

**Quy tắc giữ cả 5 phán quyết, nhưng hai trong số đó ngược dấu trên chỉ số phụ:**
- R1b-c: AUC −2,8 [−5,0; −0,9]. Đối chứng hoán vị học nhanh hơn WA.
- R2-c: AUC −10,2 [−12,3; −8,3], last-24h +0,2 (ngang).
- Nghĩa là: không có residual server, WA về đích cao hơn đối chứng được đưa cửa sổ sai, nhưng tới đó chậm hơn.

**H5 đi theo chiều ngược lại.** Với EF đúng, Pareto thắng ở mọi chỉ số: AUC +14,8, acc@7d +8,1, last-24h +6,5. Vậy cái giá về ổn định của H5 ở mục 3.3 là do lỗi.

**R2x-c** so WA Pareto với đối chứng hoán vị của thang prereg, vì đối chứng hoán vị Pareto chưa được chạy lại dưới EF đúng. Phép so sánh này trộn hai thang, nên không đặt trọng số vượt quá R2-c.

**Những thay đổi khác dưới EF đúng (thăm dò, F1, F2):**
- 2,4 kbps: WA prereg còn 80,6, thấp hơn q8 4,4 điểm và q4 8,2 điểm. WA Pareto 88,6, ngang q4.
- RESISC45: WA prereg 50,8; q8 55,2; q4 56,1; WA Pareto 56,1.
- Vùng ít liên lạc: xem mục 1.3.

---

## 5. Kiểm định trên seed mới (Amendment 7, seed 16–31, EF đúng)

Bảng `tab_A7`. Đây là **các phát biểu duy nhất về thiết kế đúng mà giao thức cho phép gọi là "đã xác nhận"**. Amendment 6 chỉ là phân tích độ nhạy trên các seed đã thấy.

**A7-1, lặp lại (Holm m = 3):**

| Mã | acc@7d Δ [CI] | p_Holm | AUC Δ [CI] | last-24h Δ |
|---|---|---|---|---|
| R1b-r (EuroSAT, WA > hoán vị) | +11,4 [4,1; 19,4] | 0,011 | −0,7 [−2,2; +0,8] | +5,8 |
| R2-r (RESISC45, WA > hoán vị) | +13,5 [7,8; 19,8] | 1,8e-4 | **−8,6** [−10,5; −6,7] | +3,2 [−0,9; +7,1] |
| H5-r (Pareto > prereg, AUC) | +7,2 | | **+13,9** [13,1; 14,7], p_Holm = 9,2e-5 | +5,7 |

Mẫu hình của Amendment 6 lặp lại trên seed mới: thông tin cửa sổ sai làm giảm accuracy lúc kết thúc, nhưng không làm chậm quá trình học.

**A7-2, giá trị của thông tin cửa sổ ở 4 vùng ít liên lạc (Holm m = 8):** bảng ở mục 1.3. Không vùng nào qua.

---

## 6. Kết quả thăm dò khác

*Không có kiểm định khẳng định; mô tả bằng mean và CI. Các phần A1–A2, B, C và E chạy trên thiết kế EF gốc, nên arm nào có mức top-k đều bị lỗi ảnh hưởng. Có hơn 850 tương phản ghép cặp không hiệu chỉnh, nên vài CI không chứa 0 do ngẫu nhiên là chuyện có thể xảy ra.*

### 6.1 Thành phần thang nén (A1; Bảng `tab_A1`; Hình 5a)

acc@7d / AUC:

| Chính sách | 2,4 kbps | 1,2 kbps |
|---|---|---|
| WA prereg (none, q8, top-k) | 85,7 / 64,2 | 86,7 / 55,7 |
| WA Pareto | 88,8 / 73,1 | 84,1 / 61,8 |
| WA dense (none, q8, q4, q2) | 88,8 / 76,4 | 64,1 / 64,9 |
| WA "q4 hoặc bỏ lượt" | 88,8 / 82,1 | 83,0 / 82,0 |
| WA "q8 hoặc bỏ lượt" | 85,0 / 82,3 | 17,1 |
| q4 cố định | 88,7 / 83,3 | 83,1 / 81,9 |
| q8 cố định | 85,0 / 82,3 | 17,1 |
| q2 cố định | 11,2 | 10,4 |
| hoán vị | 79,0 / 60,8 | 85,6 / 53,3 |

- Ở 1,2 kbps q8 không bao giờ lọt cửa sổ uplink, còn q4 lọt 76 % số pass.
- Con số 86,7 của WA prereg ở 1,2 kbps có được nhờ dùng top-k cho 100 % số lượt uplink, đúng chỗ lỗi EF tác động mạnh nhất. Với EF đúng nó còn 55,3 (mục 1.3).

**Tỉ lệ mức nén WA chọn ở 2,4 kbps** (Hình 5b):

| Chiều | Thang | Phân bố |
|---|---|---|
| Downlink (vệ tinh → đất, cập nhật client) | mọi thang | fp32 77 %, q8 22 % |
| Uplink (đất → vệ tinh, mô hình toàn cục) | prereg | q8 77 %, top-20 % 15 %, top-10 % 7 % |
| Uplink | Pareto | q8 77 %, q4 17 %, top-10 % 5 % |

### 6.2 Chế độ liên kết (B1–B3; Hình 6)

- **B1, rate:** WA prereg không đơn điệu theo rate: 86,7 (1,2 kbps), 70,0 (1,8), 85,7 (2,4). Trong khi đó WA Pareto (84,1 / 88,2 / 88,8) và q4 (83,1 / 88,8 / 88,7) đều đơn điệu. Ở 9,6 kbps, không nén cũng đạt 85,0.
- **B2, tỉ số uplink:** ở 1/8, q8 sụp (16,5). Ở tỉ số 1, QI-KAN không nén đạt 84,2.
- **B3, head theo rate:** mục 1.4.

### 6.3 Hình học (C1; Bảng `tab_C`; Hình 8c)

acc@7d, thiết kế gốc:

| Arm | Walker 4×5 | 2 trạm | 1 trạm (Svalbard) |
|---|---|---|---|
| WA prereg | 88,1 | 75,5 | 69,5 |
| WA Pareto | 88,3 | 71,1 | 67,5 |
| hoán vị | 88,2 | 70,9 | 59,0 |
| q4 | 88,3 | 72,6 | 62,1 |
| q8 | 88,4 | 63,0 | 52,5 |

- AUC ở 1–2 trạm thấp với mọi arm (38,6–51,6): ở đây federation gần như không chạy nổi.
- Lợi thế của WA ở 1 trạm (+7,4 so với q4) **không còn** dưới EF đúng, và không qua kiểm định trên seed mới (mục 1.3).

### 6.4 Non-IID (E4; Bảng `tab_E4`; Hình 8b)

- WA Pareto có acc cao nhất ở mọi mức lệch nhãn: từ 85,0 (α = 0,1) đến 89,5 (IID). Phân hoạch địa lý: 85,0.
- Ở α = 0,1: WA prereg 80,6, q8 77,5 (Δ +3,1 [−0,8; +7,6], không có ý nghĩa).

### 6.5 Họ head (E1, E1b; Bảng `tab_E1`, `tab_E1b`, `tab_E1c`; Hình 10)

**Tập trung, EuroSAT:**

| Head | 19,5k | 80k | 320k |
|---|---|---|---|
| linear | 94,8 | | |
| MLP | 94,9 | 95,0 | 95,1 |
| B-spline KAN | 87,0 | 94,4 | 94,7 |
| QI-KAN | 89,6 | 92,8 | 93,2 |

**Tập trung, RESISC45:**

| Head | 25k | 80k | 320k |
|---|---|---|---|
| linear | 84,1 | | |
| MLP | 83,2 | 83,7 | 84,6 |
| B-spline KAN | 53,4 | 78,6 | 83,6 |
| QI-KAN | 59,4 | 75,2 | 79,1 |

- Learning rate {3e-4, 1e-3, 3e-3} không đổi thứ hạng (QI-KAN tốt nhất 89,7; KAN 87,7; MLP 95,0).
- **n_freq của QI-KAN:** 1 → 93,9; 3 (mặc định) → 89,6; 5 → 63,7; 8 → 21,1. Số tham số đã khớp lại theo ngân sách.
  - Mọi run FL của QI-KAN dùng n_freq = 3; chưa có run FL nào với n_freq = 1.
  - Với n_freq = 1, QI-KAN gần như chỉ là một lớp đặc trưng sin/cos. Phần cải thiện đến từ việc head đơn giản hơn, không phải từ cấu trúc "quantum-inspired".

---

## 7. Hàm ý đối với bài hội nghị (phần cũ giữ nguyên, thêm Mục 7)

Phần cũ của bài hội nghị **không sửa câu nào**. Bài có thêm Mục 7 (`sec:rerun`) với Bảng 8 (đối chiếu kết luận), Bảng 9 (trade-off) và Hình 5 (Amendment 7), cùng ba câu dẫn ở Tóm tắt, Introduction và Conclusion. Mục này liệt kê các câu trong bài mà kết quả mới làm thay đổi ý nghĩa, để thầy tự quyết có cần làm gì không (ví dụ khi trả lời reviewer, hoặc khi viết bản mở rộng sau này).

| Vị trí trong bài | Câu trong bài | Kết quả mới |
|---|---|---|
| Tóm tắt, §6.1 | WA "beats the best fixed compression level on the primary endpoint by +1.52 (p_Holm = 0.0437)" | Không lặp lại: +0,65, p_Holm = 0,43. Phán quyết H1a "not confirmed" vẫn đúng, và còn rõ hơn |
| Tóm tắt, §6.2, Kết luận | Cơ chế thắng đối chứng hoán vị "on all three criteria" | Đúng trên thiết kế gốc. Với EF đúng chỉ còn đúng ở acc@7d; AUC ngược dấu (−2,8 seed 0–15; −0,7 seed mới) |
| Tóm tắt, §6.3, Kết luận | Linear 93,70 % "above every scheduler and every larger head" | Đúng với thang prereg mà bài dùng (MLP + WA prereg 92,9 < 93,6). Với thang Pareto, MLP đạt 94,0, hơn ở acc nhưng kém 2,1 AUC |
| §6.2 | Sai số 60 s làm WA giảm còn 80,81 %; margin 10 % gỡ lại | Với 16 seed không thấy suy giảm (83,6–86,7) |
| §6.6 | Ở 1,2 kbps thang prereg tốt hơn | Là sản phẩm của lỗi EF; với EF đúng WA prereg còn 55,3 |
| §6.1 (Bảng 3, 4), §6.5 (Bảng 6) | Các so sánh với arm top-k | Bài đã gắn cảnh báo lỗi EF; A3 cho thấy các arm top-k này đo lỗi, không đo top-k |
| §7 | Lỗi EF làm tăng acc@7d của WA | Đã định lượng: +5,1 [2,5; 8,5] điểm |
| §7 | Tái lập "on the same machine type" | Nay bit-identical giữa các notebook cùng model CPU dưới stack đã ghim |

Những điều bài hội nghị nói và vẫn đúng nguyên văn:
- H1a không xác nhận; AUC −18;
- QI-KAN thua MLP;
- bytes-per-window là ràng buộc chính;
- head 80k sụp bất kể cách lập lịch;
- top-k phân kỳ là do lỗi EF.

---

## 8. Hạn chế

1. **Tất định** mới kiểm trên một model CPU (Intel Xeon @ 2,20 GHz) với torch 2.11.0+cpu.
2. **Phần thăm dò** (A1–A2, B, C, E) vẫn chạy trên thiết kế EF gốc. Chỉ các so sánh cốt lõi (F1/F2) và các family A6/A7 được chạy lại với EF đúng. Ablation WA theo từng chiều và quét chế độ chưa được lặp lại dưới EF đúng.
3. **Thiết kế "đúng" chỉ đúng theo nghĩa không đếm hai lần, không phải tối ưu.**
   - EF client vẫn hại top-k trong FedBuff bất đồng bộ.
   - Việc chọn `ef=client` làm chuẩn được quyết định sau khi đã thấy A3.
4. **Đối chứng của A7-2 là q4.** Lựa chọn này được chốt trước khi các run EF đúng cho thấy top-k còn mạnh hơn ở 1,2 kbps và 1 trạm.
5. **Một lịch pass duy nhất.** 16 seed dùng chung một lịch SGP4, nên suy diễn có điều kiện trên lịch đó; các cú sụt đồng bộ cuối run là dấu hiệu. Cách sửa: thêm nhân tố lịch, ví dụ nhiều mốc bắt đầu.
6. **acc@7d chỉ là một thời điểm.** Mọi tương phản đều được báo kèm AUC và last-24h, vì kết luận có thể đổi theo cửa sổ đánh giá.
7. **Mô hình liên kết đơn giản:** dung lượng = rate × (thời lượng − 10 s); không fading, không mất gói, không tranh chấp trạm.
8. **Đặc trưng đông lạnh** (ResNet18); chỉ huấn luyện head.
9. **FedBuff K = 4 không tối ưu**, và mọi phán quyết khẳng định đều có điều kiện trên K = 4.
10. **Seed đã lộ ở bản hội nghị:**
    - H5 kiểm trên seed 5–15 (WA Pareto chưa từng chạy ở đó).
    - H7 kiểm trên seed 8–15 (head linear chưa từng chạy ở đó).
    - Amendment 7 dùng seed 16–31, chưa run nào chạm tới.

---

## 9. Hình và bảng (`journal/figures`, `journal/tables`; đủ trong `results_book.pdf`, 14 trang)

| Tệp | Nội dung |
|---|---|
| `fig01_harness` | Sơ đồ harness: TLE → SGP4 → lịch pass → dung lượng → scheduler/codec → FedBuff |
| `fig02_geometry` | (a) Độ dài pass Planet so với Walker; (b) CDF dung lượng uplink theo rate, kèm kích thước cập nhật |
| `fig03_time_by_rate` | Accuracy theo thời gian ở 4 rate, mean ± CI 95 %, n = 16 |
| `fig04_forest_R1` | Forest plot R1 (Δ WA − arm, 3 chỉ số) |
| `fig05_mechanism` | (a) Thành phần thang A1; (b) tỉ lệ mức nén theo chiều; (c) top-k và WA khi bật/tắt EF |
| `fig06_regime_map` | (a) Chính sách × rate (B1); (b) tỉ số uplink (B2) |
| `fig07_model_fits_window` | Accuracy theo kích thước cập nhật, EuroSAT và RESISC45 |
| `fig08_robustness` | (a) margin × σ; (b) non-IID; (c) hình học; (d) FedBuff K và staleness |
| `fig09_horizon_14d` | Đường cong 14 ngày |
| `fig10_centralised_heads` | Họ head tập trung, hai dataset, và quét learning rate |
| `fig11_seed_spread` | Giá trị từng seed ở 2,4 kbps |
| `fig12_ef_correction` | Ba chế độ EF (both / client / none), EuroSAT và RESISC45 |

Có 23 bảng LaTeX. Các bảng mới so với v1.1 là `tab_A7` (Amendment 7) và các bảng F1/F2 đã có số wave 5.

Mọi hình đều có PDF vector và PNG 300 dpi, dùng bảng màu an toàn cho người mù màu. Caption trong results book là bản nháp tiếng Anh.

---

## 10. Provenance và cách tái tạo

```
python scripts/merge_journal.py          # gộp results/j/_raw -> results/j/runs (kiểm canary, đếm độ phủ)
python scripts/run_stats_journal.py      # -> results/j/stats/{cells.csv, confirmatory.json, paired_explore.csv, sensitivity_F.json}
python scripts/build_tables_journal.py   # -> journal/tables/*.tex
python scripts/paper_macros_journal.py   # -> journal/tables/paper_macros.tex
python scripts/build_figures_journal.py  # -> journal/figures/*.{pdf,png}
cd journal && latexmk -pdf results_book.tex
python scripts/build_journal_pack.py --results-only   # -> p5-results-pack.zip
```

- Mỗi notebook Kaggle (`hlongg28/p5-j-*`) nhúng mã nguồn kèm sha12 và commit.
- Mỗi run ghi `cfg_hash`, seed, model CPU và `curve_sha256`.
- Kết quả gộp nằm ở `results/j/runs/{metrics.csv, curves.csv.gz, determinism.csv, coverage.csv, manifests/}`.
- Mọi con số trong báo cáo này chép từ bảng và macro sinh tự động. Số của bài hội nghị lấy từ `paper/tables/macros.tex`.

---

## 11. Review phương pháp (ARS academic-paper-reviewer, methodology-focus, 02/12)

Toàn văn ở `REVIEW_ARS.md`. Đối tượng review là gói kết quả v1, chưa có wave 5–6.

- **Quyết định cơ học: major revision.**
  - D1 (phương pháp) bị chặn: lỗi đã công bố nhưng các kết quả bị ảnh hưởng chưa được chạy lại hay định lượng.
  - D2 (trình bày) bị chặn: một số phát biểu không truy được về bảng hoặc hình.
- **Đã xử lý:**
  - Amendment 6 và wave 5 (chạy lại dưới EF đúng);
  - Amendment 7 và wave 6 (kiểm định trên seed mới, gồm cả kiểm định định trước cho bản đồ chế độ);
  - R1b/R2 đọc là kiểm tra thao tác;
  - `tab_stability` (AUC và last-24h cho mọi bối cảnh);
  - Hình 3 chọn "cố định tốt nhất" trong mọi mức;
  - cảnh báo lỗi EF ở mọi bảng có top-k.
- **Còn mở** (đều cần thêm run):
  - nhân tố lịch pass (nhiều mốc bắt đầu);
  - QI-KAN với n_freq = 1 trong FL;
  - arm hoán vị ở K = 2 và K = 8;
  - lặp lại ablation WA theo từng chiều dưới EF đúng.

---

## Thay đổi so với v1.1 (02/12)

- Thêm kết quả wave 5 (Amendment 6) và wave 6 (Amendment 7).
- Câu "WA thắng rõ ở các chế độ ít liên lạc" của v1.1 **đã bị bác**: với EF đúng không còn, và A7-2 không xác nhận ở vùng nào.
- Thêm mục 1 (trade-off) và mục 7 (hàm ý cho bài hội nghị). Bỏ mục "Đề xuất câu chuyện cho bài journal".
- Sửa hai con số chép sai ở v1.1:
  - MLP nén thua linear **2,1** điểm AUC (v1.1 ghi 2,7; nguồn `tab_stability`: 89,4 so với 91,5);
  - dải accuracy của WA trong C3 là **83,6**–86,7 (v1.1 ghi 84,7–86,7).
- Tỉ lệ uplink WA gửi bằng top-k ở 2,4 kbps là 23 % (v1.1 ghi 22 %).
