import json

def format_tools_to_xml(tools_definition):
    """
    将原始数据的工具定义转换为 Template 需要的 JSON Schema 列表。
    原始数据结构: {'browser': {'tools': [func1, func2...]}}
    """
    tool_list = []
    if not tools_definition:
        return tool_list
    
    # 这里假设原始数据最外层是工具类别（如 'browser'），我们需要内部的函数列表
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
    
    # 暂存区，用于合并连续的 Assistant 消息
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
            # 清理空字段
            msg = {"role": "assistant"}
            if pending_assistant["content"]:
                msg["content"] = pending_assistant["content"]
            if pending_assistant["reasoning_content"]:
                msg["reasoning_content"] = pending_assistant["reasoning_content"]
            if pending_assistant["tool_calls"]:
                msg["tool_calls"] = pending_assistant["tool_calls"]
            
            new_messages.append(msg)
            # 重置
            pending_assistant = {
                "role": "assistant",
                "content": "",
                "reasoning_content": "",
                "tool_calls": []
            }
            has_pending = False

    for msg in original_messages:
        role = msg.get('role')
        # 原始数据 content 通常是一个列表，取第一个元素，或者根据结构解析
        content_obj = msg.get('content', [{}])[0] if msg.get('content') else {}
        
        # 1. 处理 System
        if role == 'system':
            tools_xml_str = ""
            # 提取工具定义
            tools_def = msg.get('tools', {})
            tools_list = format_tools_to_xml(tools_def)
            
            # 根据 Chat Template，如果有工具，通常放在 System 消息里
            # 这里我们手动构建 XML 字符串，模拟 template 行为，或者保留 tools 字段
            text_content = ""
            if tools_list:
                text_content += "# Tools\n\nYou may call one or more functions to assist with the user query.\n\nYou are provided with function signatures within <tools></tools> XML tags:\n<tools>\n"
                for t in tools_list:
                    text_content += json.dumps(t, ensure_ascii=False) + "\n"
                text_content += "</tools>\n\nFor each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n{\"name\": <function-name>, \"arguments\": <args-json-object>}\n</tool_call>\n\n"
            
            if content_obj and isinstance(content_obj, dict):
                 # 这种数据格式 system content 可能为空，主要靠 tools 定义
                 pass
            
            new_messages.append({
                "role": "system",
                "content": text_content.strip()
            })

        # 2. 处理 User
        elif role == 'user':
            flush_assistant() # 遇到 User，先把之前的 Assistant 发送出去
            text = ""
            if isinstance(msg.get('content'), str):
                text = msg.get('content')
            elif isinstance(content_obj, dict):
                text = content_obj.get('text', "")
            
            new_messages.append({
                "role": "user",
                "content": text
            })

        # 3. 处理 Assistant (需要合并)
        elif role == 'assistant':
            has_pending = True
            
            # 处理 Reasoning (Analysis)
            channel = msg.get('channel')
            if channel == 'analysis':
                text = content_obj.get('text', "")
                # 有些 analysis 是工具调用的代码
                recipient = msg.get('recipient')
                
                if recipient: 
                    # 这是一个工具调用
                    try:
                        args = json.loads(text)
                        pending_assistant["tool_calls"].append({
                            "type": "function",
                            "function": {
                                "name": recipient,
                                "arguments": json.dumps(args)
                            }
                        })
                    except:
                        # 如果不是 JSON，可能是纯文本思考
                        if text:
                            pending_assistant["reasoning_content"] += text + "\n"
                else:
                    # 纯思考
                    if text:
                        pending_assistant["reasoning_content"] += text + "\n"

            # 处理 Final Answer
            elif channel == 'final':
                text = content_obj.get('text', "")
                if text:
                    pending_assistant["content"] += text

        # 4. 处理 Tool Response
        elif role == 'tool':
            flush_assistant() # 遇到 Tool Output，先把之前的 Call 发送出去
            
            text = content_obj.get('text', "")
            # 原始数据中 tool response 没有直接对应的 call_id，
            # 标准 SFT 格式通常不需要 call_id 匹配（除非是 OpenAI 格式），
            # 但 Qwen 格式只需要 role: tool
            
            # 尝试从 content 列表提取更多信息
            full_text = ""
            if isinstance(msg.get('content'), list):
                for item in msg.get('content'):
                    if 'text' in item:
                        full_text += item['text']
            else:
                full_text = text

            new_messages.append({
                "role": "tool",
                "content": full_text
            })

    # 循环结束后，如果有残留的 assistant 消息，刷入
    flush_assistant()

    return {
        "messages": new_messages
    }

# ================= 主程序：处理完整的 Parquet 数据集 =================

import pyarrow.parquet as pq
from pathlib import Path
from config import PARQUET_DIR, PARQUET_PATTERN, SFT_DATA_FILE

def process_all_parquet_files():
    """处理所有 parquet 文件，转换为 SFT 格式"""
    # 查找所有匹配的 parquet 文件
    parquet_files = sorted(PARQUET_DIR.glob(PARQUET_PATTERN))
    
    if not parquet_files:
        print(f"❌ 未找到 Parquet 文件: {PARQUET_DIR / PARQUET_PATTERN}")
        return
    
    print(f"📁 找到 {len(parquet_files)} 个 Parquet 文件")
    
    all_converted_data = []
    total_rows = 0
    
    # 处理每个 parquet 文件
    for idx, parquet_file in enumerate(parquet_files, 1):
        print(f"\n处理文件 {idx}/{len(parquet_files)}: {parquet_file.name}")
        
        try:
            # 读取整个 parquet 文件
            table = pq.read_table(parquet_file, columns=None)
            rows = table.to_pylist()
            total_rows += len(rows)
            
            print(f"  📊 读取 {len(rows)} 条数据")
            
            # 转换每条数据
            for row_idx, raw_data in enumerate(rows):
                try:
                    converted_data = convert_mirage_to_sft_format(raw_data)
                    all_converted_data.append(converted_data)
                    
                    # 每处理 100 条显示一次进度
                    if (row_idx + 1) % 100 == 0:
                        print(f"    已转换 {row_idx + 1}/{len(rows)} 条...")
                        
                except Exception as e:
                    print(f"    ⚠️  转换第 {row_idx + 1} 条数据时出错: {e}")
                    continue
            
            print(f"  ✅ 完成: {parquet_file.name}")
            
        except Exception as e:
            print(f"  ❌ 处理文件 {parquet_file.name} 时出错: {e}")
            continue
    
    # 保存所有转换后的数据
    print(f"\n💾 保存转换后的数据到: {SFT_DATA_FILE}")
    print(f"   总计: {len(all_converted_data)} 条数据（来自 {total_rows} 条原始数据）")
    
    with open(SFT_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_converted_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ 转换完成！已保存 {len(all_converted_data)} 条 SFT 格式数据")
    
    # 显示第一条数据预览
    if all_converted_data:
        print("\n📋 第一条数据预览:")
        print(json.dumps(all_converted_data[0], indent=2, ensure_ascii=False)[:500] + "...")

if __name__ == "__main__":
    process_all_parquet_files()