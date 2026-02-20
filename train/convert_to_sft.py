import json
import pyarrow.parquet as pq
from pathlib import Path
from config import PARQUET_DIR, PARQUET_PATTERN, SFT_DATA_FILE

# ===== 你原来的两个函数不动 =====
def format_tools_to_xml(tools_definition):
    tool_list = []
    if not tools_definition:
        return tool_list
    for category, content in tools_definition.items():
        if isinstance(content, dict) and 'tools' in content:
            for tool in content['tools']:
                tool_list.append({
                    "type": "function",
                    "function": tool
                })
    return tool_list

def convert_mirage_to_sft_format(raw_data):
    original_messages = raw_data.get('messages', [])
    new_messages = []

    pending_assistant = {
        "role": "assistant",
        "content": "",
        "reasoning_content": "",
        "tool_calls": []
    }
    has_pending = False

    def flush_assistant():
        nonlocal has_pending, pending_assistant
        if has_pending:
            msg = {"role": "assistant"}
            if pending_assistant["content"]:
                msg["content"] = pending_assistant["content"]
            if pending_assistant["reasoning_content"]:
                msg["reasoning_content"] = pending_assistant["reasoning_content"]
            if pending_assistant["tool_calls"]:
                msg["tool_calls"] = pending_assistant["tool_calls"]
            new_messages.append(msg)
            pending_assistant = {
                "role": "assistant",
                "content": "",
                "reasoning_content": "",
                "tool_calls": []
            }
            has_pending = False

    for msg in original_messages:
        role = msg.get('role')
        content_obj = msg.get('content', [{}])[0] if msg.get('content') else {}

        if role == 'system':
            tools_def = msg.get('tools', {})
            tools_list = format_tools_to_xml(tools_def)

            text_content = ""
            if tools_list:
                text_content += (
                    "# Tools\n\nYou may call one or more functions to assist with the user query.\n\n"
                    "You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n"
                )
                for t in tools_list:
                    text_content += json.dumps(t, ensure_ascii=False) + "\n"
                text_content += (
                    "</tools>\n\nFor each function call, return a json object with function name and arguments "
                    "within <tool_call></tool_call> XML tags:\n<tool_call>\n"
                    "{\"name\": <function-name>, \"arguments\": <args-json-object>}\n</tool_call>\n\n"
                )

            new_messages.append({"role": "system", "content": text_content.strip()})

        elif role == 'user':
            flush_assistant()
            if isinstance(msg.get('content'), str):
                text = msg.get('content')
            else:
                text = content_obj.get('text', "") if isinstance(content_obj, dict) else ""
            new_messages.append({"role": "user", "content": text})

        elif role == 'assistant':
            has_pending = True
            channel = msg.get('channel')

            if channel == 'analysis':
                text = content_obj.get('text', "")
                recipient = msg.get('recipient')
                if recipient:
                    try:
                        args = json.loads(text)
                        pending_assistant["tool_calls"].append({
                            "type": "function",
                            "function": {"name": recipient, "arguments": json.dumps(args)}
                        })
                    except Exception:
                        if text:
                            pending_assistant["reasoning_content"] += text + "\n"
                else:
                    if text:
                        pending_assistant["reasoning_content"] += text + "\n"

            elif channel == 'final':
                text = content_obj.get('text', "")
                if text:
                    pending_assistant["content"] += text

        elif role == 'tool':
            flush_assistant()
            full_text = ""
            if isinstance(msg.get('content'), list):
                for item in msg.get('content'):
                    if isinstance(item, dict) and 'text' in item:
                        full_text += item['text']
            else:
                full_text = content_obj.get('text', "")
            new_messages.append({"role": "tool", "content": full_text})

    flush_assistant()
    return {"messages": new_messages}


# ===== 新的主程序：流式处理 + JSONL 输出 =====
def process_all_parquet_files_streaming(batch_size=256):
    parquet_files = sorted(PARQUET_DIR.glob(PARQUET_PATTERN))
    if not parquet_files:
        print(f"❌ 未找到 Parquet 文件: {PARQUET_DIR / PARQUET_PATTERN}")
        return

    # 强烈建议输出 JSONL（每行一个 JSON）
    out_path = Path(SFT_DATA_FILE)
    if out_path.suffix.lower() == ".json":
        out_path = out_path.with_suffix(".jsonl")

    print(f"📁 找到 {len(parquet_files)} 个 Parquet 文件")
    print(f"💾 输出: {out_path}")

    total_rows = 0
    total_written = 0
    total_bad = 0

    with open(out_path, "w", encoding="utf-8") as fout:
        for idx, parquet_file in enumerate(parquet_files, 1):
            print(f"\n处理文件 {idx}/{len(parquet_files)}: {parquet_file.name}")

            pf = pq.ParquetFile(parquet_file)
            file_rows = pf.metadata.num_rows
            total_rows += file_rows
            print(f"  📊 该文件行数: {file_rows}")

            # iter_batches：不会把整表读入内存
            for b_i, batch in enumerate(pf.iter_batches(batch_size=batch_size), 1):
                rows = batch.to_pylist()  # 只是一小批
                for r_i, raw_data in enumerate(rows, 1):
                    try:
                        converted = convert_mirage_to_sft_format(raw_data)
                        fout.write(json.dumps(converted, ensure_ascii=False) + "\n")
                        total_written += 1
                    except Exception as e:
                        total_bad += 1
                        # 只打印少量错误，避免刷屏
                        if total_bad <= 20:
                            print(f"    ⚠️ 转换出错（batch {b_i} row {r_i}）: {e}")
                        continue

                if b_i % 20 == 0:
                    print(f"    已处理 batch {b_i}，累计写出 {total_written} 条")

    print("\n✅ 全部完成")
    print(f"   原始总行数: {total_rows}")
    print(f"   写出总条数: {total_written}")
    print(f"   失败条数: {total_bad}")


if __name__ == "__main__":
    process_all_parquet_files_streaming(batch_size=256)