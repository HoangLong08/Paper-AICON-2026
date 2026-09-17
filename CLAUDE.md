# Paper #5 — Window-Aware Quantum-Inspired FL over LEO

Đề xuất hướng nghiên cứu ở `de-xuat/de-xuat.tex` (build bằng XeLaTeX); sổ kiểm chứng trích dẫn ở `de-xuat/citations-verified.md`.
Toàn bộ thực nghiệm dự kiến chạy trên Kaggle free tier (< 3 GPU-giờ). Cơ chế đóng gói script tái dùng từ `../4-Conference-DAU/scripts/build_kaggle_script.py`.

## Kaggle MCP

Server: **Kaggle official MCP** — `https://www.kaggle.com/mcp` (HTTP, OAuth 2.0), khai báo trong `.mcp.json`. Không cần cài gì local.

- **Xác thực / hết hạn token**: gõ `/mcp` → chọn `kaggle` → *Authenticate* → Allow trên trình duyệt. Token tĩnh `~/.kaggle/access_token` (KGAT_) chỉ dùng cho `kaggle` CLI, **không** dùng được cho MCP.
- **Tool read-only** đã allow sẵn trong `.claude/settings.local.json`; tool ghi (`save_notebook`, `upload_dataset_file`, `cancel_notebook_session`, `submit_to_competition`, `create_*`, `update_*`) luôn hỏi trước khi gọi.

Quy trình thực nghiệm chuẩn:

| Bước | Tool |
|---|---|
| Kiểm tra quota GPU tuần trước khi push | `get_accelerator_quota` |
| Tìm / kiểm tra dataset (EuroSAT) | `search_datasets`, `get_dataset_info`, `list_dataset_files` |
| Đẩy script lên và chạy | `save_notebook` (chạy top-to-bottom) hoặc `create_notebook_session` |
| Theo dõi | `get_notebook_session_status` (poll), `list_notebook_session_output` |
| Tải kết quả về `results/` | `download_notebook_output` / `download_notebook_output_zip` |
| Huỷ khi chạy sai | `cancel_notebook_session` |

Mỗi lần push phải ghi lại commit + sha12 file nguồn (theo cơ chế của `build_kaggle_script.py`) để con số trong paper truy ngược được.
