# 数据集下载与解析

## 需要配置的环境

仅跑 **下载 + 解析** 时：

| 项目 | 说明 |
|------|------|
| **Python** | 3.8+（推荐 3.12） |
| **huggingface-cli** | `pip install "huggingface_hub[cli]"`（或 `hf` 命令） |
| **HuggingFace 登录** | MiroVerse 需在 [huggingface.co](https://huggingface.co) 同意数据集条款，或 `huggingface-cli login` |
| **解析依赖** | FineWeb 解析需：`pip install pandas pyarrow` |

跑 **完整 OpenResearcher**（评测/Agent）时，见仓库根目录 `README.md` 与 `.env.template` 配置。

---

## 一、下载脚本

在仓库根目录或本目录执行：

```bash
bash datasets/download_datasets.sh
# 或（当前在 datasets/ 时）
bash download_datasets.sh
```

**下载内容与路径：**

| 顺序 | 数据集 | 本地路径 |
|------|--------|----------|
| 1 | HuggingFaceFW/fineweb | `datasets/data/fineweb/` |
| 2 | miromind-ai/MiroVerse-v0.1 | `datasets/data/miroverse/`（jsonl 在子目录 **jsonl_sft/** 下） |

所有数据统一在 **`datasets/data/`**。MiroVerse 各文件示例：`datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl` 等。

---

## 二、解析脚本一览

均位于 **`datasets/`**，默认数据目录为 **`datasets/data/`**：

| 脚本 | 用途 | 输入 | 输出 |
|------|------|------|------|
| **parse_fineweb_to_docs.py** | FineWeb parquet → doc | parquet 路径（默认 `data/fineweb/...` 下） | `.json` / `.jsonl`（`-o` 指定） |
| **count_jsonl_sft.py** | 统计 jsonl 行数 | jsonl_sft 目录（默认 `data/miroverse/jsonl_sft`） | 控制台：每文件行数 + 合计 |
| **filter_main_trace_qa.py** | 单文件：先统计行数，再按比例抽样并抽 QA | 单个 jsonl | `{stem}_main_trace.jsonl`、`{stem}_main_trace_qa.jsonl` |
| **filter_all_jsonl_sft.py** | 先统计所有 jsonl 行数，再对每个文件按比例抽样并抽 QA | jsonl_sft 目录 | 每个 jsonl 对应一组 `_main_trace.jsonl`、`_main_trace_qa.jsonl` |
| **extract_qa_sample.py** | 从单个 jsonl 随机抽样一定比例，只输出 QA | 单个 jsonl | 单份 QA jsonl（`-o` 指定） |

**说明：** 不做「查表取前 N 条（Main Trace）」；MiroVerse 相关脚本均为 **先统计行数，再按比例（默认 10%）随机抽样**。

---

## 三、完整解析流程

### 1. FineWeb

下载后得到 `datasets/data/fineweb/`，其下可能有 `data/CC-MAIN-xxx/` 等 parquet 文件。

```bash
# 指定某个 parquet，输出为 doc 格式（.json 或 .jsonl）
python3 datasets/parse_fineweb_to_docs.py datasets/data/fineweb/data/CC-MAIN-2013-20/014_00000.parquet -o datasets/data/fineweb/fineweb_docs.jsonl

# 限制条数（预览）
python3 datasets/parse_fineweb_to_docs.py <parquet路径> -o out.jsonl -n 1000
```

输出格式每行/每条：`{"docid":"0","text":"...","url":"..."}`。

### 2. MiroVerse（jsonl_sft 下所有 jsonl）

**推荐：先统计行数，再对每个文件按 10% 抽样并抽 QA**

```bash
# 步骤 1：统计所有 jsonl 行数（每文件 + 合计）
python3 datasets/count_jsonl_sft.py datasets/data/miroverse/jsonl_sft

# 步骤 2：对每个 jsonl 按 10% 抽样，并生成 QA；输出默认与源文件同目录
python3 datasets/filter_all_jsonl_sft.py datasets/data/miroverse/jsonl_sft

# 指定输出目录、抽样比例、随机种子、仅输出 QA
python3 datasets/filter_all_jsonl_sft.py datasets/data/miroverse/jsonl_sft -o datasets/data/miroverse/out --percent 10 --seed 42 --no-full-jsonl
```

每个源文件 `MiroVerse-xxx.jsonl` 会得到：

- `MiroVerse-xxx_main_trace.jsonl`：抽样后的完整对话记录（若未加 `--no-full-jsonl`）
- `MiroVerse-xxx_main_trace_qa.jsonl`：抽样后的 QA 对，每行 `{"question":"...","answer":"..."}`

### 3. 单文件 MiroVerse（仅处理一个 jsonl）

```bash
# 默认 10% 抽样，输出到输入同目录
python3 datasets/filter_main_trace_qa.py datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl

# 指定输出目录、抽样比例、仅输出 QA
python3 datasets/filter_main_trace_qa.py datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl -o datasets/data --percent 10 --no-full-jsonl
```

### 4. 仅做 QA 随机抽样（不先统计、不按「Main Trace」）

若只需从某个 jsonl 随机抽 10% 的 QA 对，可用：

```bash
python3 datasets/extract_qa_sample.py datasets/data/miroverse/jsonl_sft/MiroVerse-2WikiMultihopQA.jsonl -o datasets/data/qa_sample.jsonl -p 10
```