#!/bin/bash
# 简单下载：FineWeb + MiroVerse（jsonl 在 jsonl_sft/ 下）
# 用法: 在 OpenResearch 根目录执行 bash datasets/download_datasets.sh
#       或在 datasets 目录执行 bash download_datasets.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$SCRIPT_DIR/data"
mkdir -p "$DATA_DIR"

if ! command -v hf &> /dev/null && ! command -v huggingface-cli &> /dev/null; then
    echo "请先安装: pip install huggingface_hub[cli]"
    exit 1
fi
HF_CMD="$(command -v hf 2>/dev/null || command -v huggingface-cli)"

echo "[1/2] 下载 HuggingFaceFW/fineweb -> $DATA_DIR/fineweb"
$HF_CMD download HuggingFaceFW/fineweb \
  --repo-type dataset \
  --local-dir "$DATA_DIR/fineweb"

echo "[2/2] 下载 miromind-ai/MiroVerse-v0.1 -> $DATA_DIR/miroverse（jsonl 在 jsonl_sft/ 下）"
$HF_CMD download miromind-ai/MiroVerse-v0.1 \
  --repo-type dataset \
  --local-dir "$DATA_DIR/miroverse"

echo "完成。MiroVerse 各 jsonl 路径: $DATA_DIR/miroverse/jsonl_sft/*.jsonl"
