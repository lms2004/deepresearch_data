import pyarrow.parquet as pq
import json
from pathlib import Path
from config import PARQUET_DIR, PARQUET_PATTERN

# 获取第一个 parquet 文件用于检查
parquet_files = sorted(PARQUET_DIR.glob(PARQUET_PATTERN))
if not parquet_files:
    raise FileNotFoundError(f"未找到 Parquet 文件: {PARQUET_DIR / PARQUET_PATTERN}")

parquet_path = parquet_files[0]
print(f"检查文件: {parquet_path.name}")

table = pq.read_table(parquet_path, columns=None)   # 若文件巨大不想全读，见下方“只扫一小段”
first = table.slice(0, 1).to_pylist()[0]            # pylist -> dict

out_path = parquet_path.with_suffix(".first_row.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(first, f, ensure_ascii=False, indent=2, default=str)

print("saved:", out_path)
print(json.dumps(first, ensure_ascii=False, indent=2, default=str))