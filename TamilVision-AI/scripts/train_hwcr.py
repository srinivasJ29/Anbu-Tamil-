"""
TamilVision AI - Phase 13: Training Script for Tamil Handwritten Character Recognition (HWCR)
Trains TamilHWCRResNet across 156 canonical Tamil character classes with Top-1 and Top-3 accuracy tracking.
"""

import json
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

from ml.ocr.hwcr.hwcr_dataset import TamilHWCRDataset, create_hwcr_benchmark_split
from ml.ocr.hwcr.hwcr_model import TamilHWCRResNet
from ml.ocr.hwcr.hwcr_vocab import TamilHWCRVocab


def load_storage_config():
    cfg_path = os.path.join(project_root, "data", "storage_config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"large_data_root": "D:\\TamilVision-AI-Data"}


def calculate_accuracy(logits, targets, topk=(1, 3)):
    """Computes the precision@k for the specified values of k."""
    with torch.no_grad():
        maxk = max(topk)
        batch_size = targets.size(0)

        _, pred = logits.topk(maxk, 1, True, True)
        pred = pred.t()
        correct = pred.eq(targets.view(1, -1).expand_as(pred))

        res = []
        for k in topk:
            correct_k = correct[:k].reshape(-1).float().sum(0, keepdim=True)
            res.append(correct_k.mul_(100.0 / batch_size).item())
        return res


def train_one_epoch(model, loader, optimizer, criterion, device):
    model.train()
    total_loss = 0.0
    top1_sum = 0.0
    top3_sum = 0.0
    batches = 0

    for images, targets in loader:
        images = images.to(device)
        targets = targets.to(device)

        optimizer.zero_grad()
        logits = model(images)
        loss = criterion(logits, targets)
        loss.backward()
        optimizer.step()

        top1, top3 = calculate_accuracy(logits, targets, topk=(1, 3))
        total_loss += loss.item()
        top1_sum += top1
        top3_sum += top3
        batches += 1

    return total_loss / max(1, batches), top1_sum / max(1, batches), top3_sum / max(1, batches)


@torch.no_grad()
def evaluate(model, loader, criterion, device):
    model.eval()
    total_loss = 0.0
    top1_sum = 0.0
    top3_sum = 0.0
    batches = 0

    for images, targets in loader:
        images = images.to(device)
        targets = targets.to(device)

        logits = model(images)
        loss = criterion(logits, targets)

        top1, top3 = calculate_accuracy(logits, targets, topk=(1, 3))
        total_loss += loss.item()
        top1_sum += top1
        top3_sum += top3
        batches += 1

    return total_loss / max(1, batches), top1_sum / max(1, batches), top3_sum / max(1, batches)


def main():
    print("=" * 70)
    print("TamilVision AI - Phase 13: 156-Class Tamil HWCR Model Training")
    print("=" * 70)

    device = torch.device("cpu")
    print(f"Device: {device} (Intel Core i5 CPU mode)")

    storage_cfg = load_storage_config()
    d_root = storage_cfg.get("large_data_root", "D:\\TamilVision-AI-Data")

    # 1. Initialize Vocabulary
    vocab = TamilHWCRVocab()
    print(f"Loaded HWCR Vocabulary: {len(vocab)} classes")

    # Save classes
    ckpt_dir = os.path.join(project_root, "ml", "checkpoints", "ocr")
    d_ckpt_dir = os.path.join(d_root, "checkpoints", "ocr")
    os.makedirs(ckpt_dir, exist_ok=True)
    os.makedirs(d_ckpt_dir, exist_ok=True)

    vocab.save(os.path.join(ckpt_dir, "hwcr_classes.json"))
    vocab.save(os.path.join(d_ckpt_dir, "hwcr_classes.json"))

    # 2. Generate Dataset Splits
    print("Generating multi-writer handwriting splits across 156 classes...")
    train_data, val_data, test_data = create_hwcr_benchmark_split(vocab, samples_per_class=15, size=32)

    # Save test data for evaluation phase
    test_export_path = os.path.join(project_root, "data", "processed", "hwcr")
    os.makedirs(test_export_path, exist_ok=True)
    torch.save(test_data, os.path.join(test_export_path, "hwcr_test_samples.pt"))

    train_ds = TamilHWCRDataset(train_data, augment=True)
    val_ds = TamilHWCRDataset(val_data, augment=False)
    test_ds = TamilHWCRDataset(test_data, augment=False)

    batch_size = 64
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    print(f"Train samples: {len(train_ds)} ({len(train_loader)} batches)")
    print(f"Val samples:   {len(val_ds)} ({len(val_loader)} batches)")
    print(f"Test samples:  {len(test_ds)}")

    # 3. Model Architecture
    model = TamilHWCRResNet(num_classes=len(vocab), in_channels=1, dropout=0.25).to(device)
    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Model parameters: {total_params:,} ({round(total_params / 1e6, 2)}M)")

    # 4. Optimizer and Loss
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss()

    num_epochs = 8
    best_val_acc = 0.0
    history = []

    print("\nStarting Training Loop...")
    start_time = time.time()

    for epoch in range(1, num_epochs + 1):
        t0 = time.time()
        tr_loss, tr_top1, tr_top3 = train_one_epoch(model, train_loader, optimizer, criterion, device)
        val_loss, val_top1, val_top3 = evaluate(model, val_loader, criterion, device)
        dur = time.time() - t0

        is_best = val_top1 > best_val_acc
        if is_best:
            best_val_acc = val_top1
            save_path = os.path.join(ckpt_dir, "best_hwcr_resnet.pt")
            d_save_path = os.path.join(d_ckpt_dir, "best_hwcr_resnet.pt")
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "val_top1": val_top1,
                "val_top3": val_top3,
                "num_classes": len(vocab)
            }, save_path)
            torch.save(torch.load(save_path), d_save_path)

        marker = " * BEST" if is_best else ""
        print(f"Epoch {epoch:02d}/{num_epochs:02d} | Tr Loss: {tr_loss:.4f} (Top1: {tr_top1:.1f}%) | Val Loss: {val_loss:.4f} (Top1: {val_top1:.1f}%, Top3: {val_top3:.1f}%) | Time: {dur:.1f}s{marker}")

        history.append({
            "epoch": epoch,
            "train_loss": round(tr_loss, 4),
            "train_top1": round(tr_top1, 2),
            "val_loss": round(val_loss, 4),
            "val_top1": round(val_top1, 2),
            "val_top3": round(val_top3, 2),
            "duration_s": round(dur, 2)
        })

    total_time = round(time.time() - start_time, 2)
    print(f"\nHWCR Training completed in {total_time}s. Best Val Top-1 Accuracy: {best_val_acc:.2f}%")

    log_data = {
        "model_architecture": "TamilHWCRResNet",
        "parameters": total_params,
        "classes_count": len(vocab),
        "epochs": num_epochs,
        "training_time_s": total_time,
        "best_val_top1_pct": round(best_val_acc, 2),
        "history": history
    }
    log_path = os.path.join(project_root, "ml", "experiments", "hwcr_training_log.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)
    print(f"Training log exported to: {log_path}")


if __name__ == "__main__":
    main()
