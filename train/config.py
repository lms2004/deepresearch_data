"""
配置文件 - 统一管理所有文件路径和参数
请根据你的实际环境修改以下路径
"""
from pathlib import Path

# ================= 基础路径配置 =================
# 项目根目录（train目录的父目录）
PROJECT_ROOT = Path(__file__).parent.parent

# 数据集目录
DATASET_ROOT = PROJECT_ROOT / "OpenResearcher-Dataset" / "seed_42"

# ================= 数据文件路径 =================
# Parquet 数据文件路径（inspect_parquet.py 使用）
PARQUET_FILE = DATASET_ROOT / "train-00000-of-00003.parquet"

# 导出的第一行 JSON 文件路径（convert_to_sft.py 使用）
FIRST_ROW_JSON = DATASET_ROOT / "train-00000-of-00003.first_row.json"

# SFT 格式数据文件路径（train_sft.py 使用）
SFT_DATA_FILE = Path(__file__).parent / "sft_ready_data.json"

# ================= 模型配置 =================
# 模型路径（可以是 HuggingFace 模型ID 或本地路径）
MODEL_PATH = "Qwen/Qwen2.5-7B-Instruct"

# 输出目录（训练结果保存路径）
OUTPUT_DIR = Path(__file__).parent / "output_mirage_agent"

# ================= 训练配置 =================
# 训练参数（可以在 train.py 中直接修改，或在这里统一配置）
TRAINING_CONFIG = {
    "num_train_epochs": 3,
    "per_device_train_batch_size": 2,
    "gradient_accumulation_steps": 4,
    "learning_rate": 2e-4,
    "max_seq_length": 4096,
    "logging_steps": 10,
    "save_strategy": "epoch",
}

# ================= 验证路径是否存在 =================
def validate_paths():
    """验证关键路径是否存在，如果不存在则打印警告"""
    warnings = []
    
    if not PARQUET_FILE.exists():
        warnings.append(f"⚠️  Parquet 文件不存在: {PARQUET_FILE}")
    
    if not FIRST_ROW_JSON.exists():
        warnings.append(f"⚠️  First row JSON 文件不存在: {FIRST_ROW_JSON}")
    
    if warnings:
        print("\n".join(warnings))
        print("\n请检查 config.py 中的路径配置是否正确。\n")
    else:
        print("✅ 所有路径配置正确。")
    
    return len(warnings) == 0

if __name__ == "__main__":
    # 运行此文件可以验证路径配置
    print("当前配置路径:")
    print(f"  PROJECT_ROOT: {PROJECT_ROOT}")
    print(f"  DATASET_ROOT: {DATASET_ROOT}")
    print(f"  PARQUET_FILE: {PARQUET_FILE}")
    print(f"  FIRST_ROW_JSON: {FIRST_ROW_JSON}")
    print(f"  SFT_DATA_FILE: {SFT_DATA_FILE}")
    print(f"  OUTPUT_DIR: {OUTPUT_DIR}")
    print()
    validate_paths()

