# STATE.md — Mất ngữ cảnh? Đọc file này trước

**Cập nhật: 17/09/2026.**

## Đang ở đâu
- Đề xuất: `de-xuat/de-xuat.tex` (đã chốt 3 đóng góp C1/C2/C3, 17 trích dẫn kiểm chứng).
- Preregistration: `docs/preregistration.md` (bản gốc + Amendment 1 sau E0). **Không sửa, chỉ append.**
- Kế hoạch triển khai: `C:\Users\Admin\.claude\plans\de-xuat-de-xuat-pdf-hi-n-t-i-t-i-bright-balloon.md`.
- Mã: `src/` (orbit, data, models, compress, fed, eval), `scripts/` (run_orbit, run_features, run_models, run_fl, build_kaggle_script), `tests/` (24 test, pass).
- E0 đã chạy local: `results/e0_orbit/` (passes_planet.csv, pass_stats.csv, capacity_table.csv, manifest).

## Việc kế tiếp (theo thứ tự)
1. Kaggle: `/mcp → kaggle → Authenticate`; `get_accelerator_quota`.
2. Push `notebooks/kaggle_features.py` (GPU, Internet On, dataset `apollo2506/eurosat-dataset`) → tải `run-manifest.json` về `results/features/`.
3. Push E1 (CPU, kernelDataSources = notebook features) → `results/e1_models/metrics.csv`.
4. Push E2/E3/E4/E5 (CPU, chia shard) → gộp `metrics_shard*.csv`.
5. `scripts/run_stats.py`, `scripts/build_tables.py`, `scripts/check_paper.py`.

## Quyết định đã chốt (không mở lại nếu không có lý do mới)
- Backbone ResNet18 ImageNet đông lạnh, **không fine-tune** (tránh rò tín hiệu tập trung).
- Họ head: linear / mlp / kan (B-spline, 9 tham số/cạnh) / qikan (Fourier ω học được, chia sẻ theo đầu vào, 6/cạnh + K/đầu vào). Không CNN.
- Ngân sách {19,5k; 80k; 320k} — bội của bước width KAN, sai lệch ≤ 5 %.
- Mức nén không bị thống trị: none > q8 > topk20_q8 > topk10_q4 > topk5_q4 > topk2_q4.
- Rate downlink {1,2; 2,4; 9,6; 38,4} kbps; uplink = 1/4; quyết định = 2,4 kbps (Amendment 1).
- Sự thật cửa sổ = SGP4; oracle ≡ window_aware(σ=0); sống/chết của C1 = permuted.

## Chuỗi cấm (cổng check_paper.py)
"quantum advantage", "quantum speedup", "quantum supremacy", "first", "outperforms SOTA", "state-of-the-art performance", em-dash `—`.
