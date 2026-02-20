import pyarrow.parquet as pq
import json
from pathlib import Path
from config import PARQUET_FILE

parquet_path = Path(PARQUET_FILE)

table = pq.read_table(parquet_path, columns=None)   # 若文件巨大不想全读，见下方“只扫一小段”
first = table.slice(0, 1).to_pylist()[0]            # pylist -> dict

out_path = parquet_path.with_suffix(".first_row.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(first, f, ensure_ascii=False, indent=2, default=str)

print("saved:", out_path)
print(json.dumps(first, ensure_ascii=False, indent=2, default=str))