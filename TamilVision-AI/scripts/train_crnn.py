"""
Phase 6: Custom Tamil CRNN Training Script
Trains the TamilCRNN architecture with CTC Loss, early stopping, checkpointing,
and CPU/GPU auto-detection.
"""

import json
import os
import random
import shutil
import sys
import time
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from ml.ocr.recognition.crnn import TamilCRNN
from ml.ocr.recognition.vocab import TamilVocabulary
from ml.ocr.preprocessing.dataset_loader import TamilLineDataset, ctc_collate_fn
from ml.ocr.evaluation.metrics import compute_cer

CONFIG_PATH = os.path.join(BASE_DIR, "ml", "configs", "crnn_config.json")
with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f)

# Reproducibility
seed = cfg.get("seed", 42)
random.seed(seed)
np.random.seed(seed)
torch.manual_seed(seed)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(seed)

# Device
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[*] Training Device: {device} ({'GPU Acceleration' if device.type == 'cuda' else 'Intel CPU Mode'})")

# Checkpoint directories
SAVE_DIR = cfg["checkpointing"]["save_dir"]
LOCAL_SAVE_DIR = os.path.join(BASE_DIR, cfg["checkpointing"]["local_save_dir"])
os.makedirs(SAVE_DIR, exist_ok=True)
os.makedirs(LOCAL_SAVE_DIR, exist_ok=True)
EXP_DIR = os.path.join(BASE_DIR, "ml", "experiments")
os.makedirs(EXP_DIR, exist_ok=True)


def evaluate_validation(model, val_loader, criterion, vocab):
    model.eval()
    total_loss = 0.0
    total_cer = 0.0
    count = 0

    with torch.no_grad():
        for batch in val_loader:
            images = batch["images"].to(device)
            targets = batch["targets"].to(device)
            target_lengths = batch["target_lengths"].to(device)
            valid_widths = batch["valid_widths"]

            # Forward pass: (T, B, num_classes)
            log_probs = model(images)
            T, B, _ = log_probs.size()

            # Sequence length for each batch item is width // 4
            input_lengths = torch.clamp(valid_widths // 4, min=1, max=T).to(device)

            loss = criterion(log_probs, targets, input_lengths, target_lengths)
            if not torch.isinf(loss) and not torch.isnan(loss):
                total_loss += loss.item() * B

            # Greedy CTC decode
            best_paths = torch.argmax(log_probs, dim=2).transpose(0, 1)  # (B, T)
            for i in range(B):
                pred_indices = best_paths[i, :input_lengths[i]].tolist()
                pred_text = vocab.decode(pred_indices, collapse_ctc=True)
                gt_text = batch["texts"][i]
                cer = compute_cer(gt_text, pred_text)
                total_cer += cer
                count += 1

    mean_loss = total_loss / max(count, 1)
    mean_cer = total_cer / max(count, 1)
    return mean_loss, mean_cer


def main():
    print("=" * 70)
    print("TAMILVISION AI - CUSTOM CRNN OCR TRAINING PIPELINE (PHASE 6)")
    print(f"Model: {cfg['model_type']} | Vocabulary: {cfg['model']['num_classes']} tokens")
    print("=" * 70)

    # 1. Vocabulary
    vocab_file = os.path.join(BASE_DIR, cfg["dataset"]["vocab_file"])
    vocab = TamilVocabulary(vocab_file)

    # 2. Datasets
    train_manifest = os.path.join(BASE_DIR, cfg["dataset"]["train_manifest"])
    val_manifest = os.path.join(BASE_DIR, cfg["dataset"]["val_manifest"])

    train_dataset = TamilLineDataset(train_manifest, vocab, target_height=32, max_width=512)
    val_dataset = TamilLineDataset(val_manifest, vocab, target_height=32, max_width=512)

    train_loader = DataLoader(
        train_dataset,
        batch_size=cfg["training"]["batch_size"],
        shuffle=True,
        collate_fn=ctc_collate_fn,
        num_workers=cfg["hardware"]["num_workers"],
        pin_memory=False,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=cfg["training"]["batch_size"],
        shuffle=False,
        collate_fn=ctc_collate_fn,
        num_workers=cfg["hardware"]["num_workers"],
        pin_memory=False,
    )

    print(f"Loaded Train: {len(train_dataset)} lines | Validation: {len(val_dataset)} lines.")

    # 3. Model
    model = TamilCRNN(
        num_classes=len(vocab),
        rnn_hidden_size=cfg["model"]["rnn_hidden_size"],
        dropout=cfg["model"]["dropout"],
    ).to(device)

    # 4. CTC Loss & Optimizer
    criterion = nn.CTCLoss(blank=0, zero_infinity=True)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=cfg["training"]["learning_rate"],
        weight_decay=cfg["training"]["weight_decay"],
    )
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=0.5, patience=cfg["training"]["patience"]
    )

    epochs = cfg["training"]["epochs"]
    best_val_loss = float("inf")
    history = []

    print(f"\nStarting training for {epochs} epochs...")
    start_train_time = time.time()

    for epoch in range(1, epochs + 1):
        model.train()
        epoch_loss = 0.0
        n_batches = 0
        t0 = time.time()

        for batch in train_loader:
            images = batch["images"].to(device)
            targets = batch["targets"].to(device)
            target_lengths = batch["target_lengths"].to(device)
            valid_widths = batch["valid_widths"]

            optimizer.zero_grad()
            log_probs = model(images)  # (T, B, num_classes)
            T, B, _ = log_probs.size()

            input_lengths = torch.clamp(valid_widths // 4, min=1, max=T).to(device)
            loss = criterion(log_probs, targets, input_lengths, target_lengths)

            if torch.isinf(loss) or torch.isnan(loss):
                continue

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=cfg["training"]["grad_clip_norm"])
            optimizer.step()

            epoch_loss += loss.item()
            n_batches += 1

        train_loss = epoch_loss / max(n_batches, 1)
        val_loss, val_cer = evaluate_validation(model, val_loader, criterion, vocab)
        scheduler.step(val_loss)
        epoch_time = time.time() - t0

        lr_curr = optimizer.param_groups[0]["lr"]
        print(
            f"  Epoch [{epoch:02d}/{epochs:02d}] "
            f"Train Loss: {train_loss:.4f} | "
            f"Val Loss: {val_loss:.4f} | "
            f"Val CER: {val_cer * 100:.2f}% | "
            f"LR: {lr_curr:.6f} | "
            f"Time: {epoch_time:.1f}s"
        )

        is_best = val_loss < best_val_loss
        if is_best:
            best_val_loss = val_loss
            # Save checkpoint
            ckpt = {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "train_loss": train_loss,
                "val_loss": val_loss,
                "val_cer": val_cer,
                "num_classes": len(vocab),
                "config": cfg,
            }
            d_ckpt_path = os.path.join(SAVE_DIR, "best_crnn.pt")
            local_ckpt_path = os.path.join(LOCAL_SAVE_DIR, "best_crnn.pt")
            torch.save(ckpt, d_ckpt_path)
            shutil.copy2(d_ckpt_path, local_ckpt_path)
            print(f"    [★] New best model saved! (Val Loss: {val_loss:.4f})")

        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_loss": round(val_loss, 4),
            "val_cer": round(val_cer, 4),
            "lr": lr_curr,
            "duration_s": round(epoch_time, 2),
            "is_best": is_best,
        })

    total_training_time = round(time.time() - start_train_time, 2)
    print(f"\n[✓] Training completed in {total_training_time} seconds. Best Val Loss: {best_val_loss:.4f}")

    # Save training log
    log_path = os.path.join(EXP_DIR, "crnn_training_log.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump({
            "experiment": cfg["experiment_name"],
            "total_duration_s": total_training_time,
            "best_val_loss": round(best_val_loss, 4),
            "history": history
        }, f, indent=2)
    print(f"[✓] Training log saved to {log_path}")


if __name__ == "__main__":
    main()
