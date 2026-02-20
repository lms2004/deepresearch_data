"""
配置文件 - 统一管理所有文件路径和参数
请根据你的实际环境修改以下路径
"""
from pathlib import Path

# ================= 基础路径配置 =================
# 项目根目录（train目录的父目录）
PROJECT_ROOT = Path(__file__).parent.parent

# 数据集目录
DATASET_ROOT = PROJECT_ROOT / "train" / "OpenResearcher-Dataset" / "seed_42"

# ================= 数据文件路径 =================
# Parquet 数据文件路径（支持通配符匹配多个分片文件）
# 例如: train-00000-of-00003.parquet, train-00001-of-00003.parquet 等
PARQUET_PATTERN = "train-*.parquet"  # 匹配所有训练数据文件
PARQUET_DIR = DATASET_ROOT  # Parquet 文件所在目录

# SFT 格式数据文件路径（train_sft.py 使用）
SFT_DATA_FILE = Path(__file__).parent / "sft_ready_data.json"

# ================= 模型配置 =================
# 模型路径（本地路径，相对于项目根目录）
MODEL_PATH = str(PROJECT_ROOT / "train" / "models" / "Qwen" / "Qwen2.5-7B-Instruct")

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
    import glob
    warnings = []
    
    # 检查 parquet 文件
    parquet_files = list(PARQUET_DIR.glob(PARQUET_PATTERN))
    if not parquet_files:
        warnings.append(f"⚠️  未找到 Parquet 文件: {PARQUET_DIR / PARQUET_PATTERN}")
    else:
        print(f"✅ 找到 {len(parquet_files)} 个 Parquet 文件")
    
    # 检查模型路径
    model_path = Path(MODEL_PATH)
    if not model_path.exists():
        warnings.append(f"⚠️  模型路径不存在: {MODEL_PATH}")
    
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
    print(f"  PARQUET_DIR: {PARQUET_DIR}")
    print(f"  PARQUET_PATTERN: {PARQUET_PATTERN}")
    parquet_files = list(PARQUET_DIR.glob(PARQUET_PATTERN))
    if parquet_files:
        print(f"  找到的 Parquet 文件: {len(parquet_files)} 个")
        for f in parquet_files[:3]:  # 只显示前3个
            print(f"    - {f.name}")
        if len(parquet_files) > 3:
            print(f"    ... 还有 {len(parquet_files) - 3} 个文件")
    print(f"  SFT_DATA_FILE: {SFT_DATA_FILE}")
    print(f"  MODEL_PATH: {MODEL_PATH}")
    print(f"  OUTPUT_DIR: {OUTPUT_DIR}")
    print()
    validate_paths()

