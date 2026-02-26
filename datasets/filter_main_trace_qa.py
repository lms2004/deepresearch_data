"""
对单个 jsonl：先统计行数，再按比例（默认 10%）随机抽样，并输出 QA 对。

不做「查表取前 N 条（Main Trace）」；仅支持 --percent 抽样或 --main-indices 行号文件。
"""
import json
import argparse
import random
from pathlib import Path


def extract_qa(record):
    """从一条记录中抽取：第一个 user = 问题，最后一个 assistant = 最终答案。"""
    messages = record.get("messages") or []
    if not messages:
        return None
    first_user_content = None
    last_assistant_content = None
    for m in messages:
        role = m.get("role")
        content = (m.get("content") or "").strip()
        if role == "user" and first_user_content is None:
            first_user_content = content
        if role == "assistant":
            last_assistant_content = content
    if first_user_content is None or last_assistant_content is None:
        return None
    return {"question": first_user_content, "answer": last_assistant_content}


def main():
    parser = argparse.ArgumentParser(description="先统计行数，再按 10% 抽样并抽 QA（不查表取前 N 条）")
    _script_dir = Path(__file__).resolve().parent
    _default_input = _script_dir / "data" / "miroverse" / "jsonl_sft" / "MiroVerse-2WikiMultihopQA.jsonl"
    parser.add_argument(
        "input",
        nargs="?",
        default=str(_default_input),
        help="输入的 jsonl 路径",
    )
    parser.add_argument(
        "-o", "--output-dir",
        default=None,
        help="输出目录（默认与输入同目录）",
    )
    parser.add_argument(
        "--main-indices",
        default=None,
        help="可选：行号文件（每行一个 0-based 整数），按行号筛选；不传则用 --percent 抽样",
    )
    parser.add_argument(
        "--no-full-jsonl",
        action="store_true",
        help="不输出完整 jsonl，仅输出 QA",
    )
    parser.add_argument(
        "--percent",
        type=float,
        default=10.0,
        help="按比例随机抽样，默认 10",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="抽样随机种子，默认 42",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    out_dir = Path(args.output_dir) if args.output_dir else input_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # 读入全部行并统计
    all_records = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                all_records.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    total_lines = len(all_records)
    if total_lines == 0:
        print(f"无有效行: {input_path}")
        return

    # 筛选：行号文件 或 按比例随机抽样（不查表取前 N 条）
    if args.main_indices:
        with open(args.main_indices, "r", encoding="utf-8") as f:
            index_set = set(int(line.strip()) for line in f if line.strip().isdigit())
        records = [r for i, r in enumerate(all_records) if i in index_set]
        print(f"总行数 {total_lines}，按行号筛选 -> {len(records)} 条")
    else:
        random.seed(args.seed)
        k = max(1, int(total_lines * args.percent / 100))
        k = min(k, total_lines)
        records = random.sample(all_records, k)
        print(f"总行数 {total_lines}，抽样 {args.percent}% -> {len(records)} 条")

    stem = input_path.stem
    full_jsonl_path = out_dir / f"{stem}_main_trace.jsonl"
    qa_path = out_dir / f"{stem}_main_trace_qa.jsonl"

    if not args.no_full_jsonl:
        with open(full_jsonl_path, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"已写入: {full_jsonl_path} ({len(records)} 条)")

    qa_list = [extract_qa(r) for r in records]
    qa_list = [qa for qa in qa_list if qa]
    with open(qa_path, "w", encoding="utf-8") as f:
        for qa in qa_list:
            f.write(json.dumps(qa, ensure_ascii=False) + "\n")
    print(f"已写入 QA: {qa_path} ({len(qa_list)} 条)")

    if qa_list:
        print("\n--- 预览第 1 条 QA ---")
        qa = qa_list[0]
        print("Q:", qa["question"][:180] + ("..." if len(qa["question"]) > 180 else ""))
        print("A:", qa["answer"][:180] + ("..." if len(qa["answer"]) > 180 else ""))


if __name__ == "__main__":
    main()
