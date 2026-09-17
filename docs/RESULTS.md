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

## E2 — Thuật toán FL — `[CHƯA CHẠY]`

## E3 — Scheduler × rate (QUYẾT ĐỊNH, 8 seed) — `[CHƯA CHẠY]`

## E4 — Non-IID — `[CHƯA CHẠY]`

## E5 — Control — `[CHƯA CHẠY]`
