"""
从 MiroVerse-2WikiMultihopQA.jsonl 抽取 问题 + 最终答案，随机抽样 10% 输出 QA 示例。
"""
import json
import random
import argparse
from pathlib import Path


def extract_qa(record):
    """从一条记录中抽取：第一个 user 消息 = 问题，最后一个 assistant 消息 = 最终答案。"""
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
    parser = argparse.ArgumentParser(description="抽取 QA 并随机抽样 10%")
    _script_dir = Path(__file__).resolve().parent
    _default_data = _script_dir / "data"
    parser.add_argument(
        "input",
        nargs="?",
        default=str(_default_data / "MiroVerse-2WikiMultihopQA.jsonl"),
        help="输入的 jsonl 路径",
    )
    parser.add_argument(
        "-o", "--output",
        default=str(_default_data / "MiroVerse-2WikiMultihopQA_qa_sample.jsonl"),
        help="输出 QA 示例路径（默认 10%% 抽样）",
    )
    parser.add_argument(
        "-p", "--percent",
        type=float,
        default=10.0,
        help="抽样比例 0–100，默认 10",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="随机种子，默认 42",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    percent = max(0, min(100, args.percent))
    random.seed(args.seed)

    qa_list = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            qa = extract_qa(record)
            if qa:
                qa_list.append(qa)

    n_total = len(qa_list)
    n_sample = max(1, int(round(n_total * percent / 100)))
    n_sample = min(n_sample, n_total)
    sampled = random.sample(qa_list, n_sample)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for qa in sampled:
            f.write(json.dumps(qa, ensure_ascii=False) + "\n")

    print(f"总条数: {n_total}, 抽样 {percent}% -> {n_sample} 条")
    print(f"已写入: {output_path}")
    # 预览前 2 条
    for i, qa in enumerate(sampled[:2]):
        print(f"\n--- 示例 {i+1} ---")
        print("Q:", qa["question"][:200] + ("..." if len(qa["question"]) > 200 else ""))
        print("A:", qa["answer"][:200] + ("..." if len(qa["answer"]) > 200 else ""))


if __name__ == "__main__":
    main()
