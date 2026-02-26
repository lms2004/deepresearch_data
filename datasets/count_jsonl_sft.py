#!/usr/bin/env python3
"""
统计 jsonl_sft/ 下所有 *.jsonl 的行数，打印每文件行数及总行数。
"""
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_JSONL_SFT = SCRIPT_DIR / "data" / "miroverse" / "jsonl_sft"


def count_lines(path):
    """统计文件行数（非空行）。"""
    n = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                n += 1
    return n


def main():
    import argparse
    p = argparse.ArgumentParser(description="统计 jsonl_sft 下所有 jsonl 行数")
    p.add_argument("dir", nargs="?", default=str(DEFAULT_JSONL_SFT), help="jsonl_sft 目录")
    args = p.parse_args()

    jsonl_dir = Path(args.dir)
    if not jsonl_dir.is_dir():
        print(f"目录不存在: {jsonl_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(jsonl_dir.glob("*.jsonl"))
    if not files:
        print(f"未找到 *.jsonl: {jsonl_dir}", file=sys.stderr)
        sys.exit(1)

    total = 0
    print(f"{'文件':<50} {'行数':>12}")
    print("-" * 64)
    for f in files:
        n = count_lines(f)
        total += n
        print(f"{f.name:<50} {n:>12,}")
    print("-" * 64)
    print(f"{'合计':<50} {total:>12,}")
    return total


if __name__ == "__main__":
    main()
