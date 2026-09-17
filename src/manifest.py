"""Reproducibility contract — port từ 4-/src/manifest.py (paper #4), giữ nguyên
ngữ nghĩa: không có run-manifest.json => run KHÔNG TỒN TẠI với paper.

Trên Kaggle không có repo git: runner (scripts/build_kaggle_script.py) nhúng
SOURCE_COMMIT / SOURCE_DIRTY vào biến môi trường, ở đây đọc làm nguồn dự phòng.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]


def git_commit() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL)
        return out.decode().strip()
    except Exception:
        return os.environ.get("SOURCE_COMMIT") or "no-git"


def git_dirty() -> bool:
    try:
        out = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, stderr=subprocess.DEVNULL)
        return bool(out.decode().strip())
    except Exception:
        v = os.environ.get("SOURCE_DIRTY")
        return v.strip().lower() not in ("0", "false", "no") if v is not None else True


def config_hash(cfg: dict[str, Any]) -> str:
    blob = json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_config(path: str | Path) -> dict[str, Any]:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or "experiment" not in cfg:
        raise ValueError(f"{path}: config phải là mapping có khoá 'experiment'")
    return cfg


def lib_versions() -> dict[str, str]:
    v: dict[str, str] = {"python": platform.python_version()}
    for mod in ("numpy", "pandas", "torch", "torchvision", "scipy", "skyfield", "sgp4", "tifffile"):
        try:
            m = __import__(mod)
            v[mod] = getattr(m, "__version__", "?")
        except ImportError:
            v[mod] = "not-installed"
    try:
        import torch

        v["cuda"] = torch.version.cuda or "cpu-only"
        v["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none"
    except Exception:
        pass
    return v


def write_manifest(out_dir: Path, experiment: str, cfg: dict[str, Any], extra: dict[str, Any] | None = None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    man: dict[str, Any] = {
        "experiment": experiment,
        "git_commit": git_commit(),
        "git_dirty": git_dirty(),
        "config_hash": config_hash(cfg),
        "seeds": cfg.get("seeds"),
        "config": cfg,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "lib_versions": lib_versions(),
        "platform": platform.platform(),
        "kaggle_kernel": os.environ.get("KAGGLE_KERNEL_RUN_TYPE"),
    }
    if extra:
        man.update(extra)
    p = out_dir / "run-manifest.json"
    p.write_text(json.dumps(man, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return p
