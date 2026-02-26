# 数据集下载与解析

## 需要配置的环境

仅跑 **下载脚本 + 解析脚本** 时：

| 项目 | 说明 |
|------|------|
| **Python** | 3.8+（推荐 3.12，与仓库一致） |
| **huggingface-cli** | 下载 HF 数据集：`pip install "huggingface_hub[cli]"`，脚本会尝试自动安装 |
| **HuggingFace 登录** | 公开数据集（OpenResearcher、FineWeb）一般无需登录；**MiroVerse** 需在 [huggingface.co](https://huggingface.co) 登录并在数据集页同意条款，或 `huggingface-cli login` |
| **解析依赖** | `parse_fineweb_to_docs.py` 需要：`pip install pandas pyarrow` |

若跑 **完整 OpenResearcher**（评测/Agent）：

- 见仓库根目录 `README.md`：uv、Python 3.12、OpenJDK 21、tevatron、`bash setup.sh`
- 复制 `cp .env.template .env` 后配置：
  - `SERPER_API_KEY`：Serper 搜索（[serper.dev](https://serper.dev)）
  - `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL`：评测打分用

---

## 下载脚本

在仓库根目录或本目录执行：

```bash
bash datasets/download_datasets.sh
# 或（若当前在 datasets/）
bash download_datasets.sh
```

**下载内容与路径：**

| 顺序 | 数据集 | 本地路径 |
|------|--------|----------|
| 1 | HuggingFaceFW/fineweb | `datasets/data/fineweb/` |
| 2 | miromind-ai/MiroVerse-v0.1 | `datasets/data/miroverse/`（各 jsonl 在 **jsonl_sft/** 下） |

MiroVerse 下载后示例：`datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl` 等。

所有数据统一在 **`datasets/data/`**。

## 解析脚本路径

均位于 `datasets/`。FineWeb 默认输入为 `data/fineweb/` 下 parquet；MiroVerse 需指定 jsonl 路径（在 `data/miroverse/jsonl_sft/` 下）：

| 脚本 | 用途 |
|------|------|
| `parse_fineweb_to_docs.py` | FineWeb parquet → doc（默认找 `data/fineweb/...` 下 parquet） |
| `filter_main_trace_qa.py` | 筛 Main Trace 并抽 QA，需传入 jsonl，如 `data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl` |
| `extract_qa_sample.py` | 随机 10% QA 抽样，同上需传入 jsonl 路径 |

示例（2Wiki 仅 Main Trace + QA）：

```bash
python3 datasets/filter_main_trace_qa.py datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl -o datasets/data
python3 datasets/extract_qa_sample.py datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl -o datasets/data/MiroVerse-2WikiMultihopQA_qa_sample.jsonl -p 10
```
