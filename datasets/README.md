# 数据集下载与解析

## 下载脚本

在仓库根目录或本目录执行：

```bash
bash datasets/download_datasets.sh
# 或（若当前在 datasets/）
bash download_datasets.sh
```

**下载顺序与路径：**

| 顺序 | 数据集 | 保存路径 | 说明 |
|------|--------|----------|------|
| 1 | OpenResearcher/OpenResearcher-Dataset | `datasets/data/OpenResearcher-Dataset/` | 96K 轨迹 |
| 2 | OpenResearcher/OpenResearcher-Corpus | `datasets/data/OpenResearcher-Corpus/` | ~11B token 语料 |
| 3 | HuggingFaceFW/fineweb | `datasets/data/fineweb/` | 下载后由解析脚本转 doc |
| 4 | MiroVerse-2WikiMultihopQA | `datasets/data/MiroVerse-2WikiMultihopQA.jsonl` | 需 HF 同意条款，或手动放置 jsonl |

所有原始与解析结果统一在 **`datasets/data/`**。

## 解析脚本路径

均位于 `datasets/`，默认输入/输出为 `datasets/data/`：

| 脚本 | 默认输入 | 默认/常用输出 | 用途 |
|------|----------|----------------|------|
| `parse_fineweb_to_docs.py` | `data/fineweb/data/CC-MAIN-2013-20/014_00000.parquet` | `-o` 指定 .json/.jsonl | FineWeb parquet → doc |
| `filter_main_trace_qa.py` | `data/MiroVerse-2WikiMultihopQA.jsonl` | `data/`（Main Trace + QA） | 筛 Main Trace 并抽 QA |
| `extract_qa_sample.py` | `data/MiroVerse-2WikiMultihopQA.jsonl` | `data/MiroVerse-2WikiMultihopQA_qa_sample.jsonl` | 随机 10% QA 抽样 |

下载脚本会在第 3、4 步后自动调用上述解析脚本（若对应数据已存在）。
