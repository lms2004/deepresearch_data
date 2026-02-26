#!/bin/bash
# 数据集下载脚本（按依赖顺序下载，并统一使用 datasets/data 与解析脚本路径）
# 用法: 在 OpenResearch 仓库根目录执行: bash datasets/download_datasets.sh
#       或在 datasets 目录执行: bash download_datasets.sh

set -e

# 解析脚本所在目录 = datasets/
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# 仓库根目录 = OpenResearch
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
# 原始数据与解析结果统一放在 datasets/data/
DATA_DIR="$SCRIPT_DIR/data"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}SCRIPT_DIR=$SCRIPT_DIR${NC}"
echo -e "${YELLOW}DATA_DIR=$DATA_DIR${NC}"
mkdir -p "$DATA_DIR"

# 需要 huggingface-cli
if ! command -v huggingface-cli &> /dev/null; then
    echo -e "${YELLOW}huggingface-cli 未安装，尝试 pip 安装...${NC}"
    pip install -q "huggingface_hub[cli]" || true
fi
if ! command -v huggingface-cli &> /dev/null; then
    echo -e "${RED}请先安装: pip install huggingface_hub[cli]${NC}"
    exit 1
fi

# -----------------------------------------------------------------------------
# 1) OpenResearcher-Dataset（96K 轨迹，优先下载）
# -----------------------------------------------------------------------------
echo -e "\n${YELLOW}[1/4] OpenResearcher/OpenResearcher-Dataset${NC}"
OUT_OR_DATASET="$DATA_DIR/OpenResearcher-Dataset"
if [ -d "$OUT_OR_DATASET" ] && [ -n "$(ls -A "$OUT_OR_DATASET" 2>/dev/null)" ]; then
    echo -e "${GREEN}已存在，跳过: $OUT_OR_DATASET${NC}"
else
    mkdir -p "$OUT_OR_DATASET"
    huggingface-cli download OpenResearcher/OpenResearcher-Dataset --repo-type=dataset --local-dir "$OUT_OR_DATASET"
    echo -e "${GREEN}已下载: $OUT_OR_DATASET${NC}"
fi

# -----------------------------------------------------------------------------
# 2) OpenResearcher-Corpus（~11B token 语料，用于检索，体积较大）
# -----------------------------------------------------------------------------
echo -e "\n${YELLOW}[2/4] OpenResearcher/OpenResearcher-Corpus${NC}"
OUT_OR_CORPUS="$DATA_DIR/OpenResearcher-Corpus"
if [ -d "$OUT_OR_CORPUS" ] && [ -n "$(ls -A "$OUT_OR_CORPUS" 2>/dev/null)" ]; then
    echo -e "${GREEN}已存在，跳过: $OUT_OR_CORPUS${NC}"
else
    mkdir -p "$OUT_OR_CORPUS"
    huggingface-cli download OpenResearcher/OpenResearcher-Corpus --repo-type=dataset --local-dir "$OUT_OR_CORPUS"
    echo -e "${GREEN}已下载: $OUT_OR_CORPUS${NC}"
fi

# -----------------------------------------------------------------------------
# 3) FineWeb（HuggingFaceFW/fineweb，按需下载若干 parquet；解析用 parse_fineweb_to_docs.py）
# -----------------------------------------------------------------------------
echo -e "\n${YELLOW}[3/4] FineWeb (HuggingFaceFW/fineweb)${NC}"
OUT_FINEWEB="$DATA_DIR/fineweb"
mkdir -p "$OUT_FINEWEB"
if [ -d "$OUT_FINEWEB/data" ] && [ -n "$(ls -A "$OUT_FINEWEB/data" 2>/dev/null)" ]; then
    echo -e "${GREEN}已存在 parquet 目录，跳过: $OUT_FINEWEB/data${NC}"
else
    echo "下载 FineWeb 子集到 $OUT_FINEWEB（可只下载部分 shard）..."
    huggingface-cli download HuggingFaceFW/fineweb --repo-type=dataset --local-dir "$OUT_FINEWEB" --include "data/CC-MAIN-2013-20/*" 2>/dev/null || \
    huggingface-cli download HuggingFaceFW/fineweb --repo-type=dataset --local-dir "$OUT_FINEWEB"
    echo -e "${GREEN}已下载: $OUT_FINEWEB${NC}"
fi
# 解析脚本路径：若有 parquet 则解析一条示例到同目录
FIRST_PARQUET="$(find "$OUT_FINEWEB" -name "*.parquet" 2>/dev/null | head -n 1)"
if [ -n "$FIRST_PARQUET" ]; then
    echo "运行解析脚本: $SCRIPT_DIR/parse_fineweb_to_docs.py"
    python3 "$SCRIPT_DIR/parse_fineweb_to_docs.py" "$FIRST_PARQUET" -o "$OUT_FINEWEB/fineweb_docs.jsonl" -n 1000 || true
fi

# -----------------------------------------------------------------------------
# 4) MiroVerse-2WikiMultihopQA（需 HF 同意条款；得到 jsonl 后用 filter_main_trace_qa.py / extract_qa_sample.py）
# -----------------------------------------------------------------------------
echo -e "\n${YELLOW}[4/4] MiroVerse-2WikiMultihopQA${NC}"
OUT_MIRO="$DATA_DIR/MiroVerse-2WikiMultihopQA.jsonl"
if [ -f "$OUT_MIRO" ]; then
    echo -e "${GREEN}已存在: $OUT_MIRO${NC}"
else
    echo "尝试从 HuggingFace 导出 MiroVerse-2WikiMultihopQA（需已登录且同意数据集条款）..."
    python3 -c "
import sys
try:
    from datasets import load_dataset
    ds = load_dataset('miromind-ai/MiroVerse-v0.1', split='train', token=True)
    sub = ds.filter(lambda x: x.get('split') == 'MiroVerse-2WikiMultihopQA')
    sub.to_json('$OUT_MIRO')
    print('Exported to $OUT_MIRO')
except Exception as e:
    print('Export failed:', e, file=sys.stderr)
    sys.exit(1)
" 2>/dev/null && echo -e "${GREEN}已导出: $OUT_MIRO${NC}" || {
    echo -e "${YELLOW}未找到或导出失败。请将 MiroVerse-2WikiMultihopQA.jsonl 放到: $OUT_MIRO${NC}"
}
fi
if [ -f "$OUT_MIRO" ]; then
    echo "运行 Main Trace 筛选与 QA 抽取（解析脚本: $SCRIPT_DIR/filter_main_trace_qa.py）"
    python3 "$SCRIPT_DIR/filter_main_trace_qa.py" "$OUT_MIRO" -o "$DATA_DIR" || true
    echo "可选：10% 抽样 QA（解析脚本: $SCRIPT_DIR/extract_qa_sample.py）"
    python3 "$SCRIPT_DIR/extract_qa_sample.py" "$OUT_MIRO" -o "$DATA_DIR/MiroVerse-2WikiMultihopQA_qa_sample.jsonl" -p 10 || true
fi

echo -e "\n${GREEN}下载与解析步骤已跑完。数据目录: $DATA_DIR${NC}"
echo "解析脚本位置: $SCRIPT_DIR/parse_fineweb_to_docs.py, filter_main_trace_qa.py, extract_qa_sample.py"
