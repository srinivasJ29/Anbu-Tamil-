"""
TamilVision AI - High-Accuracy NLLB-200 LoRA Fine-Tuning Template for Khasi (GPU/Colab)
Note: Official facebook/nllb-200-distilled-600M omits Khasi (kha_Latn). This script
registers a custom <kha_Latn> language token (or uses Latin-script initialization),
fine-tunes with LoRA (PEFT) on D:\\TamilVision-AI-Data\\khasi\\processed\\khasi_train.jsonl,
and exports an adapter compatible with CTranslate2/Transformers API serving.
"""

import json
import os
import torch


def load_pairs(jsonl_path: str, direction: str = "kha->en", limit: int = 0):
    rows = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            item = json.loads(line)
            if item.get("direction") == direction:
                rows.append({"src": item["raw_source"], "tgt": item["target_text"]})
                if limit and len(rows) >= limit:
                    break
    return rows


def main():
    from datasets import Dataset
    from peft import LoraConfig, TaskType, get_peft_model
    from transformers import (
        AutoModelForSeq2SeqLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        Seq2SeqTrainer,
        Seq2SeqTrainingArguments,
    )

    model_name = "facebook/nllb-200-distilled-600M"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)

    # Register custom Khasi language token if not present
    if "kha_Latn" not in tokenizer.get_vocab():
        tokenizer.add_special_tokens({"additional_special_tokens": ["kha_Latn"]})
        model.resize_token_embeddings(len(tokenizer))

    lora_cfg = LoraConfig(
        task_type=TaskType.SEQ_2_SEQ_LM,
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        target_modules=["q_proj", "v_proj", "k_proj", "out_proj"],
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    data_dir = os.environ.get("KHASI_DATA_DIR", r"D:\TamilVision-AI-Data\khasi\processed")
    train_rows = load_pairs(os.path.join(data_dir, "khasi_train.jsonl"), "kha->en")
    val_rows = load_pairs(os.path.join(data_dir, "khasi_val.jsonl"), "kha->en")

    def preprocess(batch):
        tokenizer.src_lang = "kha_Latn"
        inputs = tokenizer(batch["src"], max_length=128, truncation=True)
        tokenizer.tgt_lang = "eng_Latn"
        targets = tokenizer(text_target=batch["tgt"], max_length=128, truncation=True)
        inputs["labels"] = targets["input_ids"]
        return inputs

    train_ds = Dataset.from_list(train_rows).map(preprocess, batched=True)
    val_ds = Dataset.from_list(val_rows).map(preprocess, batched=True)

    args = Seq2SeqTrainingArguments(
        output_dir="./nllb-khasi-lora",
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        learning_rate=3e-4,
        num_train_epochs=3,
        fp16=torch.cuda.is_available(),
        eval_strategy="epoch",
        save_strategy="epoch",
        predict_with_generate=True,
    )

    trainer = Seq2SeqTrainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        processing_class=tokenizer,
        data_collator=DataCollatorForSeq2Seq(tokenizer, model=model),
    )
    trainer.train()
    model.save_pretrained("./nllb-khasi-lora-final")
    tokenizer.save_pretrained("./nllb-khasi-lora-final")


if __name__ == "__main__":
    main()
