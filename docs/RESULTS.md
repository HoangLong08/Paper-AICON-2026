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
| 17/09/2026 | `627a3171ed14` (tree sạch) | `hlongg28/p5-features` v1, GPU, Internet On, dataset `apollo2506/eurosat-dataset` v6 | `[ĐANG CHẠY]` | Push bằng `scripts/push_kaggle.py --name features --gpu`; sha12 từng file nhúng trong `notebooks/kaggle_features.py` |

## E1 — Họ mô hình (Kaggle CPU) — `[CHƯA CHẠY]`

## E2 — Thuật toán FL — `[CHƯA CHẠY]`

## E3 — Scheduler × rate (QUYẾT ĐỊNH, 8 seed) — `[CHƯA CHẠY]`

## E4 — Non-IID — `[CHƯA CHẠY]`

## E5 — Control — `[CHƯA CHẠY]`
