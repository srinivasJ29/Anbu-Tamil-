"""
TamilVision AI - Khasi <-> English Seq2Seq Transformer Training & Evaluation
Trains an isolated bidirectional Khasi-English model on cleaned multi-source
Khasi corpora and exports evaluation metrics without touching Tamil checkpoints.
"""

import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, List

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.translation.evaluation.metrics import TranslationEvaluator
from ml.translation.inference.khasi_translator import KhasiBidirectionalTranslator
from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.preprocessing.dataset import translation_collate_fn
from ml.translation.preprocessing.khasi_tokenizer import KhasiSubwordTokenizer

PROCESSED_DIR = r"D:\TamilVision-AI-Data\khasi\processed"
CKPT_DIR = os.path.join(PROJECT_ROOT, "ml", "checkpoints", "translation", "khasi")
REPORT_MD = os.path.join(PROJECT_ROOT, "docs", "KHASI_TRAINING_REPORT.md")


class KhasiParallelDataset(Dataset):
    def __init__(self, jsonl_path: str, tokenizer: KhasiSubwordTokenizer, max_len: int = 48, limit: int = 0):
        self.tokenizer = tokenizer
        self.max_len = max_len
        self.samples: List[Dict] = []
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                self.samples.append(json.loads(line))
                if limit and len(self.samples) >= limit:
                    break

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Dict:
        s = self.samples[idx]
        src_ids = self.tokenizer.encode(s["source_text"], add_special_tokens=True)
        tgt_ids = self.tokenizer.encode(s["target_text"], add_special_tokens=True)
        if len(src_ids) > self.max_len:
            src_ids = src_ids[: self.max_len - 1] + [self.tokenizer.eos_id]
        if len(tgt_ids) > self.max_len:
            tgt_ids = tgt_ids[: self.max_len - 1] + [self.tokenizer.eos_id]
        return {
            "id": s["id"],
            "src_text": s["source_text"],
            "tgt_text": s["target_text"],
            "src_ids": torch.tensor(src_ids, dtype=torch.long),
            "tgt_ids": torch.tensor(tgt_ids, dtype=torch.long),
            "domain": s.get("direction", "kha->en"),
        }


def train_epoch(model, loader, optimizer, criterion, device):
    model.train()
    total_loss = 0.0
    for batch in loader:
        src = batch["src_ids"].to(device)
        tgt = batch["tgt_ids"].to(device)
        optimizer.zero_grad()
        logits = model(src, tgt[:, :-1])
        loss = criterion(logits.reshape(-1, logits.size(-1)), tgt[:, 1:].reshape(-1))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        total_loss += loss.item()
    return total_loss / max(1, len(loader))


@torch.no_grad()
def eval_epoch(model, loader, criterion, device):
    model.eval()
    total_loss = 0.0
    for batch in loader:
        src = batch["src_ids"].to(device)
        tgt = batch["tgt_ids"].to(device)
        logits = model(src, tgt[:, :-1])
        loss = criterion(logits.reshape(-1, logits.size(-1)), tgt[:, 1:].reshape(-1))
        total_loss += loss.item()
    return total_loss / max(1, len(loader))


def main():
    print("=" * 70)
    print("TamilVision AI - Khasi <-> English Seq2Seq Transformer Training")
    print("=" * 70)

    device = torch.device("cpu")
    tok_path = os.path.join(CKPT_DIR, "khasi_bpe_tokenizer.json")
    tokenizer = KhasiSubwordTokenizer.load(tok_path)
    print(f"Loaded Khasi BPE Tokenizer: {len(tokenizer)} tokens")

    train_ds = KhasiParallelDataset(os.path.join(PROCESSED_DIR, "khasi_train.jsonl"), tokenizer, max_len=48, limit=16000)
    val_ds = KhasiParallelDataset(os.path.join(PROCESSED_DIR, "khasi_val.jsonl"), tokenizer, max_len=48, limit=1500)

    collate = lambda b: translation_collate_fn(b, src_pad_id=tokenizer.pad_id, tgt_pad_id=tokenizer.pad_id)
    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True, collate_fn=collate)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False, collate_fn=collate)

    print(f"Train samples: {len(train_ds):,} ({len(train_loader)} batches) | Val samples: {len(val_ds):,}")

    model_config = {
        "src_vocab_size": len(tokenizer),
        "tgt_vocab_size": len(tokenizer),
        "d_model": 192,
        "nhead": 4,
        "num_encoder_layers": 2,
        "num_decoder_layers": 2,
        "dim_feedforward": 384,
        "dropout": 0.1,
    }
    model = TamilSeq2SeqTransformer(**model_config, pad_idx=tokenizer.pad_id).to(device)
    params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Model parameters: {params:,} ({params / 1e6:.2f}M)")

    optimizer = torch.optim.AdamW(model.parameters(), lr=8e-4, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss(ignore_index=tokenizer.pad_id, label_smoothing=0.05)

    num_epochs = 5
    best_val_loss = float("inf")
    ckpt_path = os.path.join(CKPT_DIR, "best_khasi_seq2seq.pt")
    history = []

    t_start = time.perf_counter()
    for epoch in range(1, num_epochs + 1):
        t0 = time.perf_counter()
        tr_loss = train_epoch(model, train_loader, optimizer, criterion, device)
        va_loss = eval_epoch(model, val_loader, criterion, device)
        dt = time.perf_counter() - t0
        history.append({"epoch": epoch, "train_loss": round(tr_loss, 4), "val_loss": round(va_loss, 4), "sec": round(dt, 1)})
        print(f"Epoch {epoch}/{num_epochs} | train_loss={tr_loss:.4f} | val_loss={va_loss:.4f} | time={dt:.1f}s")
        if va_loss < best_val_loss:
            best_val_loss = va_loss
            torch.save({"model_state_dict": model.state_dict(), "model_config": model_config, "val_loss": va_loss}, ckpt_path)

    total_train_s = time.perf_counter() - t_start
    print(f"Saved best checkpoint -> {ckpt_path} (best_val_loss={best_val_loss:.4f}, total={total_train_s:.1f}s)")

    # Evaluate on held-out test subset
    translator = KhasiBidirectionalTranslator(ckpt_path, tok_path, device="cpu")
    test_rows = []
    with open(os.path.join(PROCESSED_DIR, "khasi_test.jsonl"), "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                test_rows.append(json.loads(line))
            if len(test_rows) >= 120:
                break

    hyps, refs, lats = [], [], []
    for row in test_rows:
        t0 = time.perf_counter()
        pred = translator.translate(row["raw_source"], direction=row["direction"], max_length=40)
        lats.append(time.perf_counter() - t0)
        hyps.append(pred)
        refs.append(row["target_text"])

    metrics = TranslationEvaluator.evaluate_all(hyps, refs, lats)
    print("Held-Out Test Metrics:", json.dumps(metrics, indent=2))

    report_lines = [
        "# Khasi Bidirectional Translation Model Report",
        "",
        f"- **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Architecture:** `TamilSeq2SeqTransformer` (d_model={model_config['d_model']}, layers={model_config['num_encoder_layers']}, params={params:,})",
        f"- **Vocab Size:** {len(tokenizer)} BPE tokens (Latin + Khasi diacritics `ï`, `ñ`)",
        f"- **Training Samples:** {len(train_ds):,} bidirectional pairs | **Epochs:** {num_epochs} | **Total Time:** {total_train_s:.1f}s",
        f"- **Best Validation Loss:** {best_val_loss:.4f}",
        f"- **Held-Out Test Metrics (120 samples):** SacreBLEU `{metrics['sacrebleu']}`, chrF++ `{metrics['chrf2']}`, Token F1 `{metrics['token_overlap_f1']}%`, Mean Latency `{metrics.get('mean_latency_ms', 0)}ms`",
        "",
        "## Epoch History",
        "",
        "| Epoch | Train Loss | Val Loss | Time (s) |",
        "| :---: | :---: | :---: | :---: |",
    ]
    for h in history:
        report_lines.append(f"| {h['epoch']} | {h['train_loss']} | {h['val_loss']} | {h['sec']} |")

    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")
    print(f"Report written -> {REPORT_MD}")


if __name__ == "__main__":
    main()
