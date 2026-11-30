"""NWPU-RESISC45 (Cheng, Han, Lu 2017, Proc. IEEE 105(10)): dataset thứ hai của bản journal.

45 lớp × 700 ảnh RGB 256×256 (31.500 ảnh), cảnh hàng không/vệ tinh độ phân giải
0,2–30 m. Trên Kaggle (`punfake/resisc45`, Apache-2.0):
    /kaggle/input/.../NWPU-RESISC45/<lớp>/<lớp>_<iii>.jpg
Tên lớp giữ nguyên như bản phát hành gốc (kể cả "snowberg").

Không có toạ độ địa lý ⇒ không có phân hoạch geo cho dataset này. Split
stratified 70/15/15 dùng chung `stratified_split` với EuroSAT.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CLASSES = [
    "airplane", "airport", "baseball_diamond", "basketball_court", "beach", "bridge", "chaparral",
    "church", "circular_farmland", "cloud", "commercial_area", "dense_residential", "desert", "forest",
    "freeway", "golf_course", "ground_track_field", "harbor", "industrial_area", "intersection",
    "island", "lake", "meadow", "medium_residential", "mobile_home_park", "mountain", "overpass",
    "palace", "parking_lot", "railway", "railway_station", "rectangular_farmland", "river",
    "roundabout", "runway", "sea_ice", "ship", "snowberg", "sparse_residential", "stadium",
    "storage_tank", "tennis_court", "terrace", "thermal_power_station", "wetland",
]
assert len(CLASSES) == 45


def index_images(root: str | Path) -> pd.DataFrame:
    root = Path(root)
    rows = []
    for ci, c in enumerate(CLASSES):
        d = root / c
        if not d.is_dir():
            raise FileNotFoundError(f"thiếu thư mục lớp {d}")
        for p in sorted(d.glob("*.jpg")):
            rows.append({"path": p.relative_to(root).as_posix(), "class_key": c, "y": ci})
    df = pd.DataFrame(rows)
    if len(df) == 0:
        raise RuntimeError(f"không thấy ảnh dưới {root}")
    return df.reset_index(drop=True)
