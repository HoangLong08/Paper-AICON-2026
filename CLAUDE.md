# Paper #5 — Window-Aware Quantum-Inspired FL over LEO

Đề xuất hướng nghiên cứu ở `de-xuat/de-xuat.tex` (build bằng XeLaTeX); sổ kiểm chứng trích dẫn ở `de-xuat/citations-verified.md`.
Toàn bộ thực nghiệm dự kiến chạy trên Kaggle free tier (< 3 GPU-giờ). Cơ chế đóng gói script tái dùng từ `../4-Conference-DAU/scripts/build_kaggle_script.py`.

## Kaggle MCP

Server: **Kaggle official MCP** — `https://www.kaggle.com/mcp` (HTTP), khai báo trong `.mcp.json`. Không cần cài gì local.

- **Xác thực**: dùng token tĩnh `~/.kaggle/access_token` (KGAT_) qua header `Authorization: Bearer ${KAGGLE_API_TOKEN}` trong `.mcp.json` — cùng biến môi trường (User scope) mà paper 3 và 4 đã dùng. **Không** hard-code token vào `.mcp.json` vì file này commit lên git. Khi token hết hạn / đổi token: cập nhật lại biến môi trường rồi khởi động lại VS Code.
- **Không dùng OAuth** (`/mcp` → Authenticate): Kaggle đăng ký client kiểu public (`token_endpoint_auth_method: none`) nhưng không khai báo `token_endpoint_auth_methods_supported`, Claude Code (≤ 2.1.220) rơi về `client_secret_basic` và báo lỗi `client_secret_basic authentication requires a client_secret`. Nếu gặp lại lỗi này, xoá entry `kaggle|…` trong `~/.claude/.credentials.json` (`mcpOAuth`).
- Schema tool: mọi tham số bọc trong `request` (vd. `get_accelerator_quota` → `{"request": {}}`).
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
