"""
从 MiroVerse-2WikiMultihopQA.jsonl 中筛选 Main Trace，并输出对应的 QA 对。

官方统计：MiroVerse-2WikiMultihopQA 共 3001 条，其中 Main Trace 1410 条、Browse Trace 1591 条。
本地 jsonl 无 trace 类型字段，默认取「前 1410 条」为 Main Trace（常见导出顺序为 Main 在前）。
若你的数据顺序不同，可通过 --main-indices 传入 Main Trace 的行号文件（每行一个整数，0-based）。
"""
import json
import argparse
from pathlib import Path


# 官方 Main Trace 条数
DEFAULT_MAIN_TRACE_COUNT = 1410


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
    parser = argparse.ArgumentParser(description="筛选 Main Trace 并输出 QA 对")
    _script_dir = Path(__file__).resolve().parent
    _default_data = _script_dir / "data"
    parser.add_argument(
        "input",
        nargs="?",
        default=str(_default_data / "MiroVerse-2WikiMultihopQA.jsonl"),
        help="输入的 jsonl 路径",
    )
    parser.add_argument(
        "-o", "--output-dir",
        default=None,
        help="输出目录（默认与输入同目录）",
    )
    parser.add_argument(
        "--main-trace-count",
        type=int,
        default=DEFAULT_MAIN_TRACE_COUNT,
        help=f"Main Trace 条数（默认 {DEFAULT_MAIN_TRACE_COUNT}）",
    )
    parser.add_argument(
        "--main-indices",
        default=None,
        help="Main Trace 行号文件路径（每行一个 0-based 整数）。若提供则忽略 --main-trace-count，按行号筛选",
    )
    parser.add_argument(
        "--no-full-jsonl",
        action="store_true",
        help="不输出 Main Trace 完整 jsonl，仅输出 QA",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    out_dir = Path(args.output_dir) if args.output_dir else input_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # 确定 Main Trace 的行号集合
    if args.main_indices:
        with open(args.main_indices, "r", encoding="utf-8") as f:
            main_index_set = set(int(line.strip()) for line in f if line.strip().isdigit())
    else:
        main_index_set = set(range(args.main_trace_count))

    records = []
    with open(input_path, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if idx in main_index_set:
                records.append(record)

    # 输出 Main Trace 完整 jsonl
    full_jsonl_path = out_dir / "MiroVerse-2WikiMultihopQA_main_trace.jsonl"
    if not args.no_full_jsonl:
        with open(full_jsonl_path, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"已写入 Main Trace 完整记录: {full_jsonl_path} ({len(records)} 条)")

    # 抽取 QA 并输出
    qa_list = []
    for r in records:
        qa = extract_qa(r)
        if qa:
            qa_list.append(qa)
    qa_path = out_dir / "MiroVerse-2WikiMultihopQA_main_trace_qa.jsonl"
    with open(qa_path, "w", encoding="utf-8") as f:
        for qa in qa_list:
            f.write(json.dumps(qa, ensure_ascii=False) + "\n")
    print(f"已写入 Main Trace QA 对: {qa_path} ({len(qa_list)} 条)")

    if qa_list:
        print("\n--- 预览第 1 条 QA ---")
        qa = qa_list[0]
        print("Q:", qa["question"][:180] + ("..." if len(qa["question"]) > 180 else ""))
        print("A:", qa["answer"][:180] + ("..." if len(qa["answer"]) > 180 else ""))


if __name__ == "__main__":
    main()
