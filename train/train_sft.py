import torch
from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig
)
from peft import LoraConfig
from trl import SFTTrainer, SFTConfig, DataCollatorForCompletionOnlyLM

# ================= 配置参数 =================
from config import MODEL_PATH, SFT_DATA_FILE, OUTPUT_DIR

DATA_FILE = str(SFT_DATA_FILE)  # 转换为字符串，因为 load_dataset 需要字符串路径

# ================= 1. 加载 Tokenizer =================
tokenizer = AutoTokenizer.from_pretrained(
    MODEL_PATH, 
    trust_remote_code=True
)
tokenizer.pad_token = tokenizer.eos_token

# 关键：验证 Tokenizer 是否能正确处理 reasoning_content
# 你之前提供的 tokenizer_config.json 必须位于 MODEL_PATH 中
# 或者你可以手动在这里加载那个模板字符串

# ================= 2. 加载数据集 =================
dataset = load_dataset("json", data_files=DATA_FILE, split="train")

# ================= 3. 数据格式化函数 =================
# SFTTrainer 需要把 messages 列表转换为纯文本 prompt
def formatting_prompts_func(example):
    output_texts = []
    for messages in example['messages']:
        # apply_chat_template 会自动读取 tokenizer_config.json 中的模板
        # 将 reasoning_content 渲染为 <think>...</think>
        # 将 tool_calls 渲染为 <tool_call>...</tool_call>
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False
        )
        output_texts.append(text)
    return output_texts

# ================= 4. 定义 Masking (只训练回答部分) =================
# 我们只希望模型学习 Assistant 的输出（包括思考和工具调用），不学习 User 的提问
# Qwen2.5 的回答引导符通常是 "<|im_start|>assistant\n"
response_template = "<|im_start|>assistant\n"
collator = DataCollatorForCompletionOnlyLM(
    response_template=response_template,
    tokenizer=tokenizer
)

# ================= 5. 加载模型 (QLoRA) =================
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
)

model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH,
    quantization_config=bnb_config,
    device_map="auto",
    trust_remote_code=True,
    attn_implementation="flash_attention_2" # 如果显卡支持 FlashAttn2 建议开启
)

# ================= 6. LoRA 配置 =================
peft_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
)

# ================= 7. 训练设置 =================
training_args = SFTConfig(
    output_dir=OUTPUT_DIR,
    num_train_epochs=3,
    per_device_train_batch_size=2, # 根据显存调整
    gradient_accumulation_steps=4,
    learning_rate=2e-4,
    fp16=False,
    bf16=True, # Ampere 架构显卡(3090/4090/A100)建议开启 bf16
    logging_steps=10,
    save_strategy="epoch",
    max_seq_length=4096, # 根据你的数据长度调整，Agent 数据通常较长
    packing=False,       # 使用 CompletionOnlyLM 时通常不建议开启 packing
)

# ================= 8. 开始训练 =================
trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    args=training_args,
    peft_config=peft_config,
    formatting_func=formatting_prompts_func,
    data_collator=collator,
)

print("Starting training...")
trainer.train()

print("Saving model...")
trainer.save_model(OUTPUT_DIR)