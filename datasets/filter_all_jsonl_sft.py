#!/usr/bin/env python3
"""
先统计 jsonl_sft/ 下所有 jsonl 行数，再对每个文件按 10% 抽样并抽 QA。

不做查表取前 N 条（Main Trace），仅按比例抽样。
"""
import sys
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
FILTER_SCRIPT = SCRIPT_DIR / "filter_main_trace_qa.py"
COUNT_SCRIPT = SCRIPT_DIR / "count_jsonl_sft.py"
DEFAULT_JSONL_SFT = SCRIPT_DIR / "data" / "miroverse" / "jsonl_sft"


def main():
    import argparse
    p = argparse.ArgumentParser(description="先统计所有 jsonl 行数，再按 10% 抽样并抽 QA（不查表）")
    p.add_argument("dir", nargs="?", default=str(DEFAULT_JSONL_SFT), help="jsonl_sft 目录")
    p.add_argument("-o", "--output-dir", default=None, help="输出目录（默认与各 jsonl 同目录）")
    p.add_argument("--percent", type=float, default=10.0, help="抽样比例，默认 10")
    p.add_argument("--seed", type=int, default=42, help="随机种子")
    p.add_argument("--no-full-jsonl", action="store_true", help="仅输出 QA，不输出完整 jsonl")
    args = p.parse_args()

    jsonl_dir = Path(args.dir)
    if not jsonl_dir.is_dir():
        print(f"目录不存在: {jsonl_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(jsonl_dir.glob("*.jsonl"))
    if not files:
        print(f"未找到 *.jsonl: {jsonl_dir}", file=sys.stderr)
        sys.exit(1)

    # 1) 先统计所有 jsonl 行数
    print("========== 统计所有 jsonl 行数 ==========")
    subprocess.run([sys.executable, str(COUNT_SCRIPT), str(jsonl_dir)], check=True)

    # 2) 再对每个文件按比例抽样
    print(f"\n========== 按 {args.percent}% 抽样并抽 QA ==========")
    for f in files:
        cmd = [sys.executable, str(FILTER_SCRIPT), str(f), "--percent", str(args.percent), "--seed", str(args.seed)]
        if args.output_dir:
            cmd += ["-o", str(args.output_dir)]
        if args.no_full_jsonl:
            cmd += ["--no-full-jsonl"]
        print(f"  {f.name} ...")
        subprocess.run(cmd, check=True)
    print("全部完成。")


if __name__ == "__main__":
    main()
