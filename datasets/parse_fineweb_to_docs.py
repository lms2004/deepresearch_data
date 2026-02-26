"""
将 FineWeb parquet 解析为目标格式：
{ "docid": "0", "text": "...", "url": "..." }
"""
import json
import argparse
from pathlib import Path


def clean_url(url):
    """去掉 url 外层的尖括号（若有）。"""
    if url is None or (isinstance(url, float) and str(url) == "nan"):
        return ""
    s = str(url).strip()
    if s.startswith("<") and s.endswith(">"):
        return s[1:-1]
    return s


def parse_parquet_to_docs(parquet_path, output_path=None, limit=None):
    try:
        import pandas as pd
    except ImportError:
        raise SystemExit("请先安装: pip install pandas pyarrow")

    df = pd.read_parquet(parquet_path)
    docs = []

    for i, row in df.iterrows():
        docid = str(int(i)) if isinstance(i, (int, float)) else str(i)
        text = row.get("text", "")
        if hasattr(text, "item"):
            text = str(text) if text is not None else ""
        elif text is None or (isinstance(text, float) and str(text) == "nan"):
            text = ""
        else:
            text = str(text)

        url = clean_url(row.get("url", ""))

        doc = {
            "docid": docid,
            "text": text,
            "url": url,
        }
        docs.append(doc)
        if limit is not None and len(docs) >= limit:
            break

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        if output_path.endswith(".jsonl"):
            with open(out, "w", encoding="utf-8") as f:
                for d in docs:
                    f.write(json.dumps(d, ensure_ascii=False) + "\n")
        else:
            with open(out, "w", encoding="utf-8") as f:
                json.dump(docs, f, ensure_ascii=False, indent=2)
        print(f"已写入 {len(docs)} 条到 {output_path}")
    return docs


def main():
    parser = argparse.ArgumentParser(description="解析 FineWeb parquet 为目标 doc 格式")
    _script_dir = Path(__file__).resolve().parent
    _default_parquet = _script_dir / "data" / "fineweb" / "data" / "CC-MAIN-2013-20" / "014_00000.parquet"
    parser.add_argument(
        "parquet",
        nargs="?",
        default=str(_default_parquet),
        help="parquet 文件路径",
    )
    parser.add_argument("-o", "--output", help="输出文件路径（.json 或 .jsonl）")
    parser.add_argument("-n", "--limit", type=int, help="最多转换条数（用于预览）")
    args = parser.parse_args()

    docs = parse_parquet_to_docs(args.parquet, output_path=args.output, limit=args.limit)

    # 控制台预览前 3 条
    for d in docs[:3]:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        print("---")
    if len(docs) > 3:
        print(f"... 共 {len(docs)} 条")


if __name__ == "__main__":
    main()
