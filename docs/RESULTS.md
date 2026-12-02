# RESULTS.md — Nhật ký thí nghiệm + provenance (append-only)

> Mỗi run một dòng: ngày (tuyệt đối), commit, config, seed, Kaggle version, kết quả tóm tắt, kết luận.
> Không xoá run xấu. Số chưa có dòng ở đây = `[PLACEHOLDER]`.
> Dạng provenance: `Bảng/Hình ← results/<exp>/metrics.csv ← scripts/<x>.py --config configs/<y>.yaml @commit <hash>, seeds {…}, Kaggle <slug> v<n>`

## E0 — Harness quỹ đạo (local, CPU)

| Ngày | Commit | Nguồn | Kết quả | Ghi chú |
|---|---|---|---|---|
| 17/09/2026 | (commit đầu) | `scripts/run_orbit.py --config configs/e0_orbit.yaml`; TLE `data/tle/planet_20260917.txt` sha256 `de36cdd0…066f` (118 vệ tinh, chọn 20 FLOCK NORAD nhỏ nhất) | Planet: 3.105 pass/7 ngày, 22,18 pass/vệ tinh/ngày, duration median 360 s (p10 186, p90 396), gap median 59 phút, contact 8,30 %. Walker 4×5@550 km: 3.527 pass, median 439 s | Mô tả hình học, không phải số hiệu năng. Dung lượng cửa sổ → Amendment 1 (lưới rate) |

## Features (Kaggle GPU)

| Ngày | Commit | Kaggle | Kết quả | Ghi chú |
|---|---|---|---|---|
| 17/09/2026 | `627a3171ed14` | `hlongg28/p5-features` **v1** | ERROR sau 30 s | Đường dẫn dataset: Kaggle mount ở `/kaggle/input/datasets/<owner>/<slug>/`, không phải `/kaggle/input/<slug>/`. GPU = Tesla **T4 sm_75**, torch 2.10+cu128 chạy được (không cần cu118) |
| 17/09/2026 | `a1e8e93bc29b` (tree sạch) | `hlongg28/p5-features` **v2**, GPU T4, Internet On, dataset `apollo2506/eurosat-dataset` v6 | COMPLETE, ~14 phút GPU. `features_resnet18.npz` sha256 `b38b933288920a9c5ead6365270eb5e4b2fe4580a81f0834ffaca3f784701132` (27.000×512, split 18.900/4.050/4.050, forward 120 s). **E0b: 27.000/27.000 tile có GeoTIFF tag** (UTM zone 30–34 → lat 28–65°, lon −21–34°), `geo_available=true` | Cache đã tải về `results/features/` (sha khớp), là input `kernel_sources` cho mọi notebook CPU. Số này là đầu vào, không phải kết quả |

## E1 — Họ mô hình (Kaggle CPU)

| Ngày | Commit | Kaggle | Kết quả (test acc %, mean ± std, 5 seed) | Kết luận |
|---|---|---|---|---|
| 17/09/2026 | `a438201faf02` (sạch) | `hlongg28/p5-e1-models` v1, CPU, input `p5-features` v2 (sha `b38b9332…`) | 19,5k: linear 94,85±0,11 · MLP **95,06±0,14** · KAN 86,93±0,59 · QI-KAN 89,44±0,55. 80k: MLP 95,07±0,21 · KAN 94,34±0,22 · QI-KAN 92,77±0,23. 320k: MLP 95,20±0,12 · KAN 94,73±0,18 · QI-KAN 93,18±0,16 | **H2 THẤT BẠI** (prereg §1): QI-KAN thua MLP 5,6 điểm tại 19,5k, vượt xa ngưỡng −0,5. Fallback đã preregister áp dụng: C2 = phát hiện âm trung thực. Ghi chú mô tả (không phải claim): QI-KAN > KAN B-spline ở 19,5k, < KAN ở 80k/320k. Tái lập chéo local cùng cache: sai lệch tối đa 0,64 điểm/ô (CPU khác nền tảng); số Kaggle là bản ghi. `results/e1_models/metrics.csv` |

## Ghi chú tái lập — số thread (17/09/2026)

Đo trên smoke synthetic: cùng seed, `torch.set_num_threads(1)` cho acc 0,4822 dù chạy 1 hay 2 process; chạy với số thread mặc định cho 0,4467. ⇒ Số thread đổi thứ tự rút gọn dấu phẩy động và lệch quỹ đạo huấn luyện. **Mọi run FL chính thức (E2–E5) cố định 1 thread/process**, ghi `torch_threads_per_process` trong manifest. E1 (tập trung) chạy thread mặc định trên Kaggle; sai lệch chéo local ≤ 0,64 điểm là cùng nguyên nhân, nhỏ hơn khoảng cách mọi kết luận H2.

Run thật đầu tiên (local, cấu hình quyết định, seed 0, dùng để đo thời gian, **không phải số báo cáo**): `window_aware` 428 s/run; `none_drop` suy biến (uplink 600 bps, cap median 25,6 KiB < 80 KB ⇒ `up 0/3078`, global không tới vệ tinh). Đây là hệ quả của mô hình liên kết đã preregister, không phải lỗi; ghi trong paper.

**Kiểm lịch pass Kaggle vs local (18/09/2026):** sha256 TLE trên Kaggle `fea7c513faa4…` ≠ local `de36cdd0…` chỉ do CRLF (Windows) vs LF; sha chuẩn hoá LF của file local = `fea7c513faa4`. `passes_planet.csv` do Kaggle tự sinh (tải từ output `p5-e2-algos`) trùng local ở mọi cột dùng trong sim (sat, gs, t_rise, t_set, duration_s: sai lệch 0,0); `max_elev_deg` lệch ≤ 1,5e-13 (không dùng). ⇒ Mọi run FL trên Kaggle dùng đúng lịch E0.

## E2 — Thuật toán FL

| Ngày | Commit | Kaggle | Kết quả (acc@7d %, mean ± std, 5 seed; rate 2,4 kbps, QI-KAN 19,5k, Dirichlet 0,5) | Ghi chú |
|---|---|---|---|---|
| 18/09/2026 | `bf3add650f3c` (sạch) | `hlongg28/p5-e2-algos` v1, CPU 4 process × 1 thread, input `p5-features` v2 | window_aware: FedAvg 88,06 ± 0,81 · FedProx (μ=0,01) 88,15 ± 0,78 · FedBuff 87,53 ± 2,04. none_drop: FedAvg 17,76 ± 7,76 · FedProx 17,82 ± 7,74 · FedBuff 14,84 ± 6,12 | none_drop suy biến ở cả ba thuật toán (uplink không lọt). FedBuff đạt 758 phiên bản global so với 81 của FedAvg/FedProx nhưng acc@7d không cao hơn. Trung bình 289 s/run. `results/e2_algos/` |

## E3 — Scheduler × rate (QUYẾT ĐỊNH)

| Ngày | Commit | Kaggle | Kết quả tại rate quyết định 2,4 kbps (8 seed) | Kết luận |
|---|---|---|---|---|
| 18/09/2026 | `bf3add650f3c` | `p5-e3-s0..s3` (4 shard, 240 run) | acc@7d: window_aware 87,06 ± 2,69 · oracle 87,06 (trùng khít, σ=0) · fixed_q8 84,25 ± 1,86 · permuted 80,62 ± 7,70 · fixed_topk10_q4 24,81 · fixed_topk5_q4 24,59 · fixed_topk2_q4 20,81 · none_drop 14,95 · fixed_topk20_q8 12,68. AUC chuẩn hoá: fixed_q8 **0,820** > window_aware 0,650 > permuted 0,610. last-24h: fixed_q8 **84,83** > window_aware 80,64 > permuted 76,84. Friedman χ²=55,9, p≈0, Kendall W=0,87 | **H1a KHÔNG ĐẠT**: thắng endpoint (+2,81 điểm) nhưng thua AUC (−17,0) và last-24h (−4,19); chênh 2,81 < 2σ sàn nhiễu (5,60, xem E5b). **H1b**: dấu dương cả 3 chỉ số, 8/8 seed. Sàn p_Holm 0,0547 với n=8 ⇒ Amendment 3, đang chạy `p5-e3b-seeds` (seed 8–15) |

### E3b — bổ sung seed 8–15 (Amendment 3), **n = 16, phán quyết cuối của H1**

| Ngày | Commit | Kaggle | Kết quả tại 2,4 kbps, n = 16 seed | Phán quyết |
|---|---|---|---|---|
| 18/09/2026 | `4aa29fd46986` (sạch) | `p5-e3b-seeds` (72 run) | acc@7d: window_aware 86,42 ± 2,28 · fixed_q8 84,91 ± 2,18 · permuted 76,75 ± 8,05 · fixed_topk5_q4 25,73 · fixed_topk10_q4 22,39 · fixed_topk2_q4 18,07 · none_drop 15,93 · fixed_topk20_q8 12,72. **wa − fixed_q8**: acc@7d **+1,52** (p_Holm 0,0437, r_rb +0,57) · last-24h **−5,39** (p_Holm 0,0002) · AUC **−18,11** (p_Holm 0,0002). **wa − permuted**: +9,67 / +2,72 / +3,29, p_Holm 0,0002 / 0,0052 / 0,0002 | **H1a KHÔNG XÁC NHẬN.** Đạt ngưỡng ở primary nhưng (i) co-primary AUC và chỉ số ổn định đều **ngược chiều và có ý nghĩa**, (ii) chênh +1,52 điểm < 2σ sàn nhiễu 5,60. **H1b XÁC NHẬN** trên cả ba chỉ số ⇒ cơ chế dự báo cửa sổ có tác dụng thật, nhưng không đủ để vượt một mức lượng tử hoá cố định chọn đúng. Verdict máy: `results/stats/e3_h1.json → verdict_decisive` |

Độ nhạy sai số dự báo cửa sổ (σ giây, 8 seed): σ=0 → 86,4 · σ=15 → 87,1 · σ=30 → 86,3 · σ=60 → 80,8; thêm biên an toàn 10 % phục hồi: σ=30 → 87,3 · σ=60 → 85,9. Cơ chế chịu được sai số tới ~30 s; ở 60 s cần biên an toàn.

Quan sát cơ chế (`results/e3_sched/curves`): `fixed_q8` đạt ~88 % từ ngày 2 rồi tụt còn 84,3 % ngày 7 (drop-from-peak 0,048); mọi mức top-k đạt đỉnh 76–82 % rồi **phân kỳ** về ~20 % (drop 0,55–0,64); `window_aware` lên chậm (50,7 % ngày 1) nhưng drop nhỏ nhất (0,022). `none_drop` chết vì payload 81,5 KB không lọt cap uplink median 25,6 KiB.

## E4 — Non-IID

| Ngày | Commit | Kaggle | Kết quả acc@7d (%, 5 seed) | Kết luận |
|---|---|---|---|---|
| 18/09/2026 | `bf3add650f3c` | `p5-e4-noniid` (75 run) | Dirichlet α=0,1: wa 82,22 · ftk20 9,76 · none 16,47. α=0,5: 87,53 · 10,93 · 14,84. α=1,0: 88,43 · 10,64 · 16,48. IID: 84,69 · 8,57 · 22,21. **geo (k-means trên lat/lon thật từ GeoTIFF, JSD 0,156 ≈ mức α=0,5)**: 83,93 · 10,59 · 14,20 | H4 giữ dấu 5/5 mức. ⚠️ **Hạn chế phải ghi trong paper**: baseline cố định của E4 được chốt trước là `fixed_topk20_q8`, mà E3 cho thấy đây là mức tệ nhất ⇒ H4 chỉ nói "wa > một baseline yếu", không nói gì về wa vs `fixed_q8` |

## E5 — Control

| Ngày | Commit | Kaggle | Kết quả | Kết luận |
|---|---|---|---|---|
| 18/09/2026 | `bf3add650f3c` | `p5-e5-s0/s1` (104 run) | **E5b sàn nhiễu (8 seed, cấu hình quyết định)**: mean 87,28 · std **2,80** · min 81,80 · max 89,60 ⇒ ngưỡng bôi đậm 2σ = **5,60 điểm**. **E5c khớp tham số** (acc@7d %, none_drop → window_aware): linear 5.130 tham số **93,37 → 93,70** · MLP 19,4k 70,09 → 93,08 · KAN 18,8k 33,19 → 79,36 · QI-KAN 20,4k (E3) 14,95 → 87,06 · MLP 80k 9,76 → 37,09 · KAN 79,9k 12,85 → 27,01 · QI-KAN 79,9k 10,11 → 43,49 | **Kết quả mạnh nhất của cả bài**: head `linear` 20,5 KB fp32 **lọt thẳng** cap uplink 25,6 KiB nên không cần nén và đạt 93,7 % — cao hơn mọi cấu hình QI-KAN. ⇒ Ở chế độ liên kết này, **thu nhỏ mô hình cho vừa cửa sổ hiệu quả hơn lập lịch nén**. Mọi head 80k đều sụp, xác nhận ràng buộc chặn là byte/cửa sổ |

## E6 — Thang nén mở rộng (THĂM DÒ, Amendment 2)

| Ngày | Commit | Kaggle | Kết quả acc@7d (%, 5 seed) | Ghi chú |
|---|---|---|---|---|
| 18/09/2026 | `35f06a989ae2` | `p5-e6-ladder` (50 run) | rate 2,4 kbps: **fixed_q4 88,75 ± 0,31** · window_aware(ext) 88,69 ± 0,52 · window_aware(prereg) 87,53 ± 2,04 · permuted(ext) 81,17 ± 2,25 · fixed_q2 18,76 ± 6,91. rate 1,2 kbps: window_aware(prereg) 85,64 ± 3,96 · window_aware(ext) 83,85 ± 3,07 · fixed_q4 82,56 ± 3,55 · permuted(ext) 67,45 ± 10,08 · fixed_q2 13,18 ± 10,61 | **Dán nhãn THĂM DÒ**, không dùng cho H1. Lượng tử hoá dày 4-bit là mức tốt nhất và ổn định nhất ở 2,4 kbps; thang mở rộng giúp window-aware bớt dao động (std 2,04 → 0,52). Ở 1,2 kbps thứ hạng đảo lại |

## Bản thảo paper (18/09/2026)

Không có run mới. Mục này ghi provenance của các dẫn xuất dùng trong `paper/main.tex`.

| Dẫn xuất | Provenance |
|---|---|
| `paper/tables/macros.tex` (**mới**) | `← results/stats/{e3_h1,e5_floor,e1_h2}.json + {e3,e6}_summary.csv + e5_family.csv + results/e0_orbit/{capacity_table,pass_stats}.csv + results/e4_noniid/metrics.csv ← scripts/build_tables.py:macros() @commit e96ac98` |
| `paper/figures/fig_e5c.pdf` (**mới**) | `← results/stats/e5_family.csv + results/e0_orbit/capacity_table.csv ← scripts/build_figures.py:fig_e5c() @commit e96ac98` |
| `paper/tables/tab_{e0,e1,e3,h1,e4,e5c,e6}.tex` | không đổi số; chỉ thêm `\footnotesize` + `adjustbox` (bảng một cột tràn khung IEEEtran) và nhãn đọc được cho E6 thay cho tag thô |
| `paper/refs.bib` (**mới**) | `← de-xuat/citations-verified.md`, 25 entry, mỗi entry có một dòng VERIFIED/PARTIAL trong sổ |

**Quy tắc mới bắt đầu từ đây:** mọi con số trong **văn xuôi** của paper phải đi qua một macro trong `macros.tex`. Không gõ số trực tiếp vào `main.tex`. Cổng `scripts/check_paper.py` không kiểm được điều này, nên đây là kỷ luật của người viết.

**Verify citation đợt 2 (18/09/2026):** `hypatia`, `starperf`, `nsthreeleo`, `schuld`, `fourierkangcf`, `tr38811`, `tr38821` VERIFIED; `efficientkan` PARTIAL. ⚠️ Phát hiện: **TR 38.821 thuộc Release 16, TR 38.811 thuộc Release 15**; ghi chú "3GPP NTN Rel-17" ở `de-xuat.tex` dòng 164 là sai. Nội dung hai TR chưa đọc nguyên văn nên chỉ trích làm bối cảnh chuẩn hoá, không lấy tham số nào. Xem `de-xuat/citations-verified.md`.

---

# Journal (preregistration Amendment 4) — harness tất định, n = 16, ablation A–D

> Mọi số journal ở `results/j/` (gộp bằng `scripts/merge_journal.py`). Số hội nghị phía trên GIỮ NGUYÊN, không trộn.
> Plan: `configs/journal/_plan.json` (19 nhóm, 292 cfg, 4.630 job). Notebook `p5-j-<shard>`, owner `hlongg28`.

## Chẩn đoán không tất định (30/11/2026, local, trước khi sửa)

Trùng lặp cấu hình quyết định `wa_r2400` giữa các notebook hội nghị (acc@7d): seed 0, 2, 4 khớp ở cả E3/E5/E6; seed 1: E3 0,8696 = E6 0,8696 ≠ E5-s1 0,8738; seed 5: E3 0,8802 ≠ E5-s1 0,8936; seed 3: E3 0,8790 = E5-s1 0,8790 ≠ E6 0,8815. Probe local (`MKL` mặc định, 1 ngày mô phỏng): cùng job chạy một mình / sau 1 job khác / sau 2 job khác → cùng sha `1d0eb3b13a65` ⇒ không do lịch sử process. Nhóm máy suy ra: {E3-s0, E3-s1, E3-s2, E5-s0, E6} vs {E3-s3, E5-s1} ⇒ khác ISA CPU. Sửa: `src/determinism.py` (Amendment 4).

## Lần đẩy

| Ngày | Commit | Plan sha12 | Notebook | Nội dung | Kết quả |
|---|---|---|---|---|---|
| 30/11/2026 | `1be38e624126` (sạch) | `49cf681a074c` | `p5-j-w0s0/1/2` v1, CPU, input `p5-features` | Cổng W0 nấc 0 (MKL_CBWR=AVX2,STRICT + ATEN avx2 + oneDNN AVX2): 8 job × 3 notebook | **KHÔNG QUA.** w0s0, w0s1 = Intel Xeon @2.20GHz: 8/8 job trùng sha từng byte. w0s2 = AMD EPYC 7B12: 8/8 lệch (vd. wa 7 ngày seed 1: Intel 0,8802 vs AMD 0,8738; seed 5: 0,8914 vs 0,8936). AMD tái tạo đúng số hội nghị E5-s1 (0,8738/0,8936) ⇒ ghim không đổi gì trên AMD; Intel đổi 0,8696→0,8802 ⇒ ghim AVX2 có tác dụng nhưng MKL đi nhánh AVX2 khác nhau giữa hai hãng. Leo thang theo Amendment 4 (W0b). Thời gian 1 run 7 ngày: Intel ~530 s, AMD ~365 s |
| 30/11/2026 | `1be38e624126` (sạch) | — | `p5-feat-resisc45` v1, GPU, dataset `punfake/resisc45` | Đặc trưng ResNet18 đông lạnh RESISC45 | COMPLETE, forward 397 s GPU. `features_resnet18.npz` sha256 `4f341a48b3bc88a0535caa40463c0eadc3d583cc60b1175fc1d7795d1ac000bb` (31.500×512, 45 lớp × 700, split 22.050/4.725/4.725). Kiểm nhanh local (không phải số báo cáo): linear probe 10 epoch 83,7 % |
| 30/11/2026 | `42b68e8bbdb4` (sạch) | `49cf681a074c` | `p5-j-w0l2-0..3` (nấc 1+2: mkldnn tắt + `MKL_CBWR=COMPATIBLE,STRICT`), `p5-j-w0l1-0` (nấc 1) | Cổng W0b, cùng 8 job | Nấc 1: sha y hệt nấc 0 trên Intel (mkldnn không liên quan). Nấc 2: 4/4 notebook trùng sha từng byte, cả 4 là Intel; thời gian như nấc 0 (wa 7 ngày ~560–715 s). Kaggle giới hạn **5 phiên CPU đồng thời** |
| 30/11/2026 | `c8d4043b02a7` (dirty: chỉ `scripts/build_journal_pack.py` chưa track, KHÔNG nhúng; sha12 mọi file nhúng khớp commit) | `49cf681a074c` | `p5-j-w0l2-4..7` | Nấc 2, thêm 4 notebook để tìm máy AMD | 4/4 trùng sha với 4 notebook nấc 2 trước; **cả 8 notebook nấc 2 đều Intel**, Kaggle không cấp AMD. Thử kiểm AMD bằng WSL (Ryzen 5600H, Linux) không làm được (môi trường WSL không có pip, việc tải bootstrap bị chặn). ⇒ Chốt nấc 2 làm mặc định trong code (`src/determinism.py`) và thi hành tất định bằng **canary tham chiếu**: `configs/journal/canary_ref.json` = sha của 2 canary đo ở nấc 2; mỗi notebook chạy canary trước, lệch tham chiếu thì tự huỷ (exit 3), xoá mọi kết quả, `merge_journal.py` bỏ qua slug đó. Bản tóm tắt: `results/j/gate/w0_level{0,1,2}_runs.csv` |
| 30/11/2026 21:53 | `a2d0ceb06517` (sạch) | `_plan.json` @a2d0ceb | `p5-j-w1s0..w1s4`, CPU, input `p5-features` + `p5-feat-resisc45` | Wave 1 (E1, E1b, E2, E3, E4, E5c), nấc 2 mặc định + canary tham chiếu | Sau 7 phút cả 5 vẫn RUNNING (không notebook nào huỷ vì canary). Hàng đợi tự đẩy `w1s5, w2s0..3, w3s0..3, w4s0..4` khi có slot |
| 01/12/2026 09:44 | `a2d0ceb06517` | `_plan.json` @a2d0ceb | `p5-j-w1s5`, `p5-j-w2s0..s3` | Lượt 2: W1s5 + wave 2 (A1–A3, D, D-E1) | COMPLETE ~20:30, 0 job hoãn (7,9–10,4 h), toàn Intel, canary khớp. A1/A2/A3/D/D-E1 đủ 100 % (16 seed). **R2 XÁC NHẬN** (RESISC45 wa−perm +13,1 điểm, waext−permext +14,0; p_Holm 6,1e-5, r_rb 1,0). **H5 XÁC NHẬN** trên seed 5–15 (AUC +9,24 điểm, CI [7,8; 10,8], p_Holm 0,003; acc@7d +3,29; last-24h −5,57 ngược chiều, có ý nghĩa — báo cáo cùng). |
| 01/12/2026 | `a2d0ceb06517` | — | `p5-j-w1s0..s4` | Lượt 1 | 10,6–11,0 h; s1–s4 chạm mốc 11 h, hoãn 393 job (rẻ, cuối hàng, gồm mọi job tập trung E1/E1b) → đưa vào shard bù `m1` (commit `18f323c`, chi phí hiệu chỉnh `calib()`) |
| 01/12/2026 20:36 | `18f323ce1045` (sạch) | `_plan.json` @18f323c | `p5-j-m1s0..s4` | Lượt 3: shard bù (W1 hoãn + W3 + W4) | (chạy) — `m1s5..s9` chờ slot |
| 02/12/2026 | `18f323ce1045` | `_plan.json` @18f323c | `p5-j-m1s0..s4` | Lượt 3 (shard bù) | COMPLETE, 0 job hoãn (7,5–8,5 h), toàn Intel, canary khớp, 0 lệch sha. Độ phủ toàn chiến dịch ~80 % |
| 02/12/2026 07:26 | `18f323ce1045` (sạch) | `_plan.json` @18f323c | `p5-j-m1s5..s9` | Lượt 4 (shard bù cuối) | COMPLETE 16:09, đã gộp: **độ phủ 100 % (4.630/4.630 job)**, 0 lệch sha, canary trùng, 1 model CPU (Intel Xeon @2.20GHz). Thống kê/hình/bảng v1 ở commit `8fdac67` |
| 02/12/2026 16:45 | `8fdac67fcd5b` (sạch) | `_plan.json` @8fdac67 (`--extend f1_efcorr.yaml,f2_efcorr.yaml`) | `p5-j-w5s0..s4` | Wave 5 (Amendment 5): độ nhạy EF, `ef=client`/`none`, 672 job, makespan ước ≤ 8,2 h | (chạy; 10 phút đầu không notebook nào tự huỷ vì canary) |
| 02/12/2026 19:15 | `e45c99a8d99f` (sạch) | `_plan.json` @e45c99a (`--extend g1_confirm.yaml,g2_confirm.yaml`) | `p5-j-w6s0..s3` | Wave 6 (Amendment 7): khẳng định seed 16–31, `ef=client`, 480 job, makespan ước ≤ 7,7 h | build xong; đẩy tự động khi wave 5 nhả slot (giới hạn 5 phiên CPU) |
