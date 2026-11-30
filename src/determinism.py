"""Ghim đường tính toán số để harness TẤT ĐỊNH xuyên máy (bản journal, Amendment 4).

Vì sao cần (đo 30/11/2026, docs/RESULTS.md mục "Journal — tất định"): cùng
commit, config, seed mà acc@7d của run hội nghị lệch tới 1,3 điểm giữa các
notebook Kaggle. Probe local cho thấy kết quả KHÔNG phụ thuộc lịch sử process
(cùng job chạy một mình hay sau job khác cho cùng sha đường cong), còn đối
chiếu chéo các notebook chia đúng hai nhóm máy ⇒ nguyên nhân là khác ISA CPU
(AVX2 vs AVX-512): ATen chọn kernel vector theo CPU, MKL/oneDNN cũng vậy, và
huấn luyện khuếch đại sai khác làm tròn.

Cách ghim: ATen dùng nhánh AVX2 (mọi máy Kaggle đều có), MKL ở chế độ CNR
COMPATIBLE (nhánh SSE2, thiết kế cho tái lập chéo hãng CPU), tắt mkldnn, 1 thread.
PHẢI gọi `pin_numerics()` TRƯỚC khi import torch, ở mọi process (worker spawn
kế thừa os.environ của process cha).

Lịch sử cổng W0 (docs/RESULTS.md, Journal): nấc 0 (MKL_CBWR=AVX2) Intel ≠ AMD;
nấc 1 (tắt mkldnn) không đổi gì; nấc 2 (MKL_CBWR=COMPATIBLE,STRICT) 8/8 notebook
Intel trùng sha từng byte, thời gian như nấc 0 ⇒ nấc 2 là MẶC ĐỊNH từ đây. Kaggle
không cấp máy AMD trong 9 notebook nấc 2 nên tính tất định chéo hãng được thi hành
bằng canary tham chiếu (plan["canary_ref"]): notebook nào không tái tạo đúng sha
canary thì tự huỷ trước khi sinh dữ liệu (scripts/run_fl.py).
"""

from __future__ import annotations

import hashlib
import os
import platform

PINNED_ENV = {
    "MKL_CBWR": "COMPATIBLE,STRICT",    # MKL CNR: nhánh SSE2 chung cho mọi hãng CPU (nấc 2)
    "ATEN_CPU_CAPABILITY": "avx2",      # kernel vector của ATen
    "ONEDNN_MAX_CPU_ISA": "AVX2",       # oneDNN (mkldnn)
    "DNNL_MAX_CPU_ISA": "AVX2",         # tên cũ của biến trên
    "OMP_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
}


def pin_numerics() -> dict[str, str]:
    """Đặt (ghi đè) biến môi trường ghim — Kaggle có thể đặt sẵn OMP_NUM_THREADS
    khác nên không dùng setdefault. Leo thang thủ công (plan Bước 0) qua
    P5_PIN_OVERRIDE="MKL_CBWR=COMPATIBLE|ATEN_CPU_CAPABILITY=default" (phân cách ; hoặc |).

    Đo W0 30/11/2026 (nấc 0): Intel Xeon @2.20GHz × 2 notebook trùng sha từng byte,
    AMD EPYC 7B12 lệch — nhánh AVX2 của MKL khác nhau giữa hai hãng ⇒ leo thang."""
    for k, v in PINNED_ENV.items():
        os.environ[k] = v
    for kv in filter(None, os.environ.get("P5_PIN_OVERRIDE", "").replace("|", ";").split(";")):
        k, v = kv.split("=", 1)
        os.environ[k.strip()] = v.strip()
    return {k: os.environ.get(k, "") for k in PINNED_ENV}


def configure_torch() -> None:
    """Gọi SAU import torch, trong mỗi process chạy run."""
    import torch

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    # nấc 1: tắt mkldnn (mặc định từ khi chốt nấc 2); P5_MKLDNN_OFF=0 để bật lại khi chẩn đoán
    torch.backends.mkldnn.enabled = os.environ.get("P5_MKLDNN_OFF", "1") != "1"


def cpu_model() -> str:
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def fingerprint() -> dict[str, str]:
    """Dấu vân tay môi trường số học, ghi vào MỖI dòng kết quả."""
    import torch

    fp = {
        "fp_cpu": cpu_model(),
        "fp_torch": torch.__version__,
        "fp_cpu_capability": str(torch.backends.cpu.get_cpu_capability()),
        "fp_platform": platform.platform(),
        "fp_mkldnn": str(torch.backends.mkldnn.enabled),
    }
    for k in list(PINNED_ENV) + ["P5_PIN_OVERRIDE", "P5_MKLDNN_OFF"]:
        fp[f"fp_env_{k}"] = os.environ.get(k, "")
    return fp


def curve_sha256(curve) -> str:
    """sha256 của đường cong (DataFrame) ở dạng CSV 9 chữ số có nghĩa — so canary
    giữa các máy. acc là tỉ lệ đếm trên 4.050 ảnh test nên mọi sai khác huấn luyện
    làm đổi một dự đoán đều lệch ≥ 2,5e-4, lớn hơn nhiều mức làm tròn này."""
    blob = curve.to_csv(index=False, float_format="%.9g").encode("utf-8")
    return hashlib.sha256(blob).hexdigest()
