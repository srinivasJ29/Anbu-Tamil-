"""
TamilVision AI - Phase 8: Model B Sequence-to-Sequence Translation Training Script
Trains the TamilSeq2SeqTransformer on tokenized parallel pairs with validation evaluation and checkpoint selection.
"""

import json
import math
import os
import sys
import time
from datetime import datetime
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.preprocessing.dataset import TamilEnglishTranslationDataset, translation_collate_fn
from ml.translation.preprocessing.tokenizer import SubwordTokenizer
from ml.translation.evaluation.metrics import TranslationEvaluator


def load_storage_config():
    cfg_path = os.path.join(project_root, "data", "storage_config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"large_data_root": "D:\\TamilVision-AI-Data"}


def train_epoch(model, dataloader, optimizer, criterion, device, pad_idx):
    model.train()
    total_loss = 0.0
    num_batches = 0

    for batch in dataloader:
        src = batch["src_ids"].to(device)  # (batch, src_len)
        tgt = batch["tgt_ids"].to(device)  # (batch, tgt_len)

        # Decoder input is tgt without last token
        tgt_input = tgt[:, :-1]
        # Expected output is tgt without first token (bos)
        tgt_expected = tgt[:, 1:]

        optimizer.zero_grad()
        logits = model(src, tgt_input)  # (batch, tgt_len - 1, vocab_size)

        loss = criterion(logits.reshape(-1, logits.size(-1)), tgt_expected.reshape(-1))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        total_loss += loss.item()
        num_batches += 1

    return total_loss / max(1, num_batches)


@torch.no_grad()
def evaluate_epoch(model, dataloader, criterion, device):
    model.eval()
    total_loss = 0.0
    num_batches = 0

    for batch in dataloader:
        src = batch["src_ids"].to(device)
        tgt = batch["tgt_ids"].to(device)

        tgt_input = tgt[:, :-1]
        tgt_expected = tgt[:, 1:]

        logits = model(src, tgt_input)
        loss = criterion(logits.reshape(-1, logits.size(-1)), tgt_expected.reshape(-1))

        total_loss += loss.item()
        num_batches += 1

    return total_loss / max(1, num_batches)


def main():
    print("=" * 70)
    print("TamilVision AI - Phase 8: Model B Seq2Seq Transformer Training")
    print("=" * 70)

    device = torch.device("cpu")
    print(f"Device: {device} (Intel Core i5 CPU mode)")

    storage_cfg = load_storage_config()
    d_root = storage_cfg.get("large_data_root", "D:\\TamilVision-AI-Data")

    # Load Tokenizers
    tok_dir = os.path.join(project_root, "ml", "checkpoints", "translation")
    src_tok_path = os.path.join(tok_dir, "tamil_tokenizer.json")
    tgt_tok_path = os.path.join(tok_dir, "english_tokenizer.json")

    src_tokenizer = SubwordTokenizer.load(src_tok_path)
    tgt_tokenizer = SubwordTokenizer.load(tgt_tok_path)

    print(f"Loaded Tamil Tokenizer:   {len(src_tokenizer)} tokens")
    print(f"Loaded English Tokenizer: {len(tgt_tokenizer)} tokens")

    # Load Datasets
    train_path = os.path.join(project_root, "data", "train", "translation_train.jsonl")
    val_path = os.path.join(project_root, "data", "validation", "translation_val.jsonl")

    train_ds = TamilEnglishTranslationDataset(train_path, src_tokenizer, tgt_tokenizer, max_src_len=64, max_tgt_len=64)
    val_ds = TamilEnglishTranslationDataset(val_path, src_tokenizer, tgt_tokenizer, max_src_len=64, max_tgt_len=64)

    batch_size = 32
    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        collate_fn=lambda b: translation_collate_fn(b, src_pad_id=src_tokenizer.pad_id, tgt_pad_id=tgt_tokenizer.pad_id)
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=batch_size,
        shuffle=False,
        collate_fn=lambda b: translation_collate_fn(b, src_pad_id=src_tokenizer.pad_id, tgt_pad_id=tgt_tokenizer.pad_id)
    )

    print(f"Train samples: {len(train_ds)} ({len(train_loader)} batches of {batch_size})")
    print(f"Val samples:   {len(val_ds)} ({len(val_loader)} batches)")

    # Model Configuration
    d_model = 256
    nhead = 4
    num_enc_layers = 3
    num_dec_layers = 3
    dim_ff = 512
    dropout = 0.1

    model = TamilSeq2SeqTransformer(
        src_vocab_size=len(src_tokenizer),
        tgt_vocab_size=len(tgt_tokenizer),
        d_model=d_model,
        nhead=nhead,
        num_encoder_layers=num_enc_layers,
        num_decoder_layers=num_dec_layers,
        dim_feedforward=dim_ff,
        dropout=dropout,
        pad_idx=src_tokenizer.pad_id
    ).to(device)

    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Model parameters: {total_params:,} ({round(total_params / 1e6, 2)}M)")

    # Optimizer and Loss
    lr = 5e-4
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss(ignore_index=tgt_tokenizer.pad_id, label_smoothing=0.05)

    num_epochs = 10
    best_val_loss = float("inf")
    history = []
    checkpoint_dir = os.path.join(project_root, "ml", "checkpoints", "translation")
    d_checkpoint_dir = os.path.join(d_root, "checkpoints", "translation")
    os.makedirs(checkpoint_dir, exist_ok=True)
    os.makedirs(d_checkpoint_dir, exist_ok=True)

    print("\nStarting Training Loop...")
    start_time = time.time()

    for epoch in range(1, num_epochs + 1):
        ep_start = time.time()
        train_loss = train_epoch(model, train_loader, optimizer, criterion, device, src_tokenizer.pad_id)
        val_loss = evaluate_epoch(model, val_loader, criterion, device)
        duration = time.time() - ep_start

        is_best = val_loss < best_val_loss
        if is_best:
            best_val_loss = val_loss
            ckpt_path = os.path.join(checkpoint_dir, "best_seq2seq.pt")
            d_ckpt_path = os.path.join(d_checkpoint_dir, "best_seq2seq.pt")
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "val_loss": val_loss,
                "train_loss": train_loss,
                "src_vocab_size": len(src_tokenizer),
                "tgt_vocab_size": len(tgt_tokenizer),
                "d_model": d_model
            }, ckpt_path)
            # Mirror to D drive
            torch.save(torch.load(ckpt_path), d_ckpt_path)

        status_marker = " * BEST" if is_best else ""
        print(f"Epoch {epoch:02d}/{num_epochs:02d} | Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f} | Time: {duration:.1f}s{status_marker}")

        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_loss": round(val_loss, 4),
            "duration_s": round(duration, 2),
            "is_best": is_best
        })

    total_training_time = round(time.time() - start_time, 2)
    print(f"\nTraining completed in {total_training_time}s. Best Val Loss: {best_val_loss:.4f}")

    # Export Training Log
    log_data = {
        "model_architecture": "TamilSeq2SeqTransformer",
        "parameters": total_params,
        "d_model": d_model,
        "nhead": nhead,
        "encoder_layers": num_enc_layers,
        "decoder_layers": num_dec_layers,
        "epochs": num_epochs,
        "total_training_time_s": total_training_time,
        "best_val_loss": round(best_val_loss, 4),
        "history": history
    }

    log_path = os.path.join(project_root, "ml", "experiments", "translation_training_log.json")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)
    print(f"Training log exported to: {log_path}")


if __name__ == "__main__":
    main()
