"""
TamilVision AI - Joint 20-Language SentencePiece + Seq2Seq Transformer Training
Trains:
  1. Shared 12,000-token SentencePiece model across all 20 languages (byte_fallback=True
     so every script—Indic, CJK, Arabic, Cyrillic, Latin/Khasi—is losslessly encoded).
  2. Bidirectional TamilSeq2SeqTransformer conditioned on <2lang> prefix tokens across
     all 19 non-English languages <-> English (covering all 20 supported languages).
Stores large model checkpoints on D:\\TamilVision-AI-Data\\models\\multilingual_seq2seq\\.
"""

import argparse
from collections import defaultdict
from datetime import datetime
import json
import os
import random
import sys
import tempfile
import time
from typing import Dict, List

import sentencepiece as spm
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.preprocessing.dataset import translation_collate_fn

MULTI_PROCESSED_DIR = r"D:\TamilVision-AI-Data\multilingual\processed"
MODEL_DIR = r"D:\TamilVision-AI-Data\models\multilingual_seq2seq"
METRICS_JSON = os.path.join(PROJECT_ROOT, "ml", "experiments", "multilingual_training_metrics.json")
REPORT_MD = os.path.join(PROJECT_ROOT, "docs", "MULTILINGUAL_TRAINING_REPORT.md")

ALL_NON_EN_LANGS = [
    "ta", "hi", "te", "ml", "kn", "bn", "mr", "gu", "pa", "ur",
    "fr", "de", "es", "ar", "ja", "ko", "zh", "ru", "kha",
]
ALL_LANGS = ["en"] + ALL_NON_EN_LANGS
LANG_TAGS = [f"<2{code}>" for code in ALL_LANGS]


class MultilingualSeq2SeqDataset(Dataset):
    def __init__(self, samples: List[Dict], sp: spm.SentencePieceProcessor, max_len: int = 44):
        self.samples = samples
        self.sp = sp
        self.max_len = max_len
        self.bos_id = sp.bos_id()
        self.eos_id = sp.eos_id()

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Dict:
        s = self.samples[idx]
        tagged_src = f"<2{s['tgt_lang']}> {s['source']}"
        src_ids = [self.bos_id] + self.sp.encode(tagged_src, out_type=int)[: self.max_len - 2] + [self.eos_id]
        tgt_ids = [self.bos_id] + self.sp.encode(s["target"], out_type=int)[: self.max_len - 2] + [self.eos_id]
        return {
            "id": s["id"],
            "src_text": tagged_src,
            "tgt_text": s["target"],
            "src_ids": torch.tensor(src_ids, dtype=torch.long),
            "tgt_ids": torch.tensor(tgt_ids, dtype=torch.long),
            "domain": f"{s['src_lang']}->{s['tgt_lang']}",
        }


def load_balanced_splits(max_train_per_dir: int = 1000, max_val_per_dir: int = 40):
    train_samples: List[Dict] = []
    val_samples: List[Dict] = []
    spm_corpus_lines: List[str] = []
    rng = random.Random(42)

    for lang in ALL_NON_EN_LANGS:
        lang_dir = os.path.join(MULTI_PROCESSED_DIR, lang)
        tr_path = os.path.join(lang_dir, "train.jsonl")
        va_path = os.path.join(lang_dir, "val.jsonl")
        tr_rows = []
        if os.path.exists(tr_path):
            with open(tr_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        tr_rows.append(json.loads(line))
        rng.shuffle(tr_rows)
        for idx, r in enumerate(tr_rows[:max_train_per_dir]):
            train_samples.append({"id": f"{lang}_f_{idx}", "src_lang": lang, "tgt_lang": "en", "source": r["tgt"], "target": r["en"]})
            train_samples.append({"id": f"{lang}_r_{idx}", "src_lang": "en", "tgt_lang": lang, "source": r["en"], "target": r["tgt"]})
        for r in tr_rows[: min(2500, len(tr_rows))]:
            spm_corpus_lines.append(r["en"])
            spm_corpus_lines.append(r["tgt"])

        va_rows = []
        if os.path.exists(va_path):
            with open(va_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        va_rows.append(json.loads(line))
        for idx, r in enumerate(va_rows[:max_val_per_dir]):
            val_samples.append({"id": f"{lang}_vf_{idx}", "src_lang": lang, "tgt_lang": "en", "source": r["tgt"], "target": r["en"]})
            val_samples.append({"id": f"{lang}_vr_{idx}", "src_lang": "en", "tgt_lang": lang, "source": r["en"], "target": r["tgt"]})

    rng.shuffle(train_samples)
    return train_samples, val_samples, spm_corpus_lines


def train_sentencepiece(lines: List[str], vocab_size: int = 12000) -> str:
    os.makedirs(MODEL_DIR, exist_ok=True)
    prefix = os.path.join(MODEL_DIR, "multilingual_spm")
    model_path = prefix + ".model"

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as tf:
        for line in lines:
            clean = line.replace("\n", " ").strip()
            if clean:
                tf.write(clean + "\n")
        tmp_corpus = tf.name

    try:
        spm.SentencePieceTrainer.train(
            input=tmp_corpus,
            model_prefix=prefix,
            vocab_size=vocab_size,
            model_type="unigram",
            character_coverage=0.9995,
            byte_fallback=True,
            pad_id=0,
            unk_id=1,
            bos_id=2,
            eos_id=3,
            user_defined_symbols=",".join(LANG_TAGS),
            num_threads=4,
            train_extremely_large_corpus=False,
        )
    finally:
        if os.path.exists(tmp_corpus):
            os.remove(tmp_corpus)

    return model_path


def run_epoch(model, loader, criterion, device, optimizer=None, label=""):
    is_train = optimizer is not None
    model.train() if is_train else model.eval()
    total_loss = 0.0
    n_batches = len(loader)
    ctx = torch.enable_grad() if is_train else torch.no_grad()
    with ctx:
        for b_idx, batch in enumerate(loader, 1):
            src = batch["src_ids"].to(device)
            tgt = batch["tgt_ids"].to(device)
            if is_train:
                optimizer.zero_grad()
            logits = model(src, tgt[:, :-1])
            loss = criterion(logits.reshape(-1, logits.size(-1)), tgt[:, 1:].reshape(-1))
            if is_train:
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
            total_loss += loss.item()
            if is_train and (b_idx % 40 == 0 or b_idx == n_batches):
                print(f"  [{label}] batch {b_idx}/{n_batches} | avg_loss={total_loss / b_idx:.4f}", flush=True)
    return total_loss / max(1, n_batches)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-per-dir", type=int, default=350)
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=48)
    parser.add_argument("--vocab-size", type=int, default=8000)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    print("=" * 72)
    print("TamilVision AI - Joint 20-Language Seq2Seq Training Pipeline")
    print("=" * 72)
    torch.set_num_threads(6)
    device = torch.device("cpu")

    train_samples, val_samples, spm_lines = load_balanced_splits(max_train_per_dir=args.max_per_dir, max_val_per_dir=30)
    print(f"Loaded {len(train_samples):,} train pairs & {len(val_samples):,} val pairs across all 20 languages.")
    spm_path = os.path.join(MODEL_DIR, "multilingual_spm.model")
    if args.resume and os.path.exists(spm_path):
        sp = spm.SentencePieceProcessor()
        sp.load(spm_path)
        print(f"Loaded existing SentencePiece -> vocab={sp.get_piece_size()} ({spm_path})")
    else:
        print(f"Training {args.vocab_size}-token SentencePiece model on {len(spm_lines):,} multilingual sentences...")
        t_spm = time.perf_counter()
        spm_path = train_sentencepiece(spm_lines, vocab_size=args.vocab_size)
        sp = spm.SentencePieceProcessor()
        sp.load(spm_path)
        print(f"SentencePiece trained in {time.perf_counter() - t_spm:.1f}s -> vocab={sp.get_piece_size()} ({spm_path})")

    train_ds = MultilingualSeq2SeqDataset(train_samples, sp, max_len=36)
    val_ds = MultilingualSeq2SeqDataset(val_samples, sp, max_len=36)
    collate = lambda b: translation_collate_fn(b, src_pad_id=sp.pad_id(), tgt_pad_id=sp.pad_id())
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, collate_fn=collate)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, collate_fn=collate)

    model_config = {
        "src_vocab_size": sp.get_piece_size(),
        "tgt_vocab_size": sp.get_piece_size(),
        "d_model": 192,
        "nhead": 4,
        "num_encoder_layers": 2,
        "num_decoder_layers": 2,
        "dim_feedforward": 384,
        "dropout": 0.1,
    }
    model = TamilSeq2SeqTransformer(**model_config, pad_idx=sp.pad_id()).to(device)
    ckpt_path = os.path.join(MODEL_DIR, "best_multilingual_seq2seq.pt")
    best_val_loss = float("inf")
    if args.resume and os.path.exists(ckpt_path):
        prev = torch.load(ckpt_path, map_location=device, weights_only=True)
        if prev.get("model_config") == model_config:
            model.load_state_dict(prev["model_state_dict"])
            best_val_loss = float(prev.get("val_loss", float("inf")))
            print(f"Resumed weights from checkpoint (prev best_val_loss={best_val_loss:.4f})")

    params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Model: TamilSeq2SeqTransformer | params={params:,} ({params / 1e6:.2f}M) | batches/epoch={len(train_loader)}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs, eta_min=2e-4)
    criterion = nn.CrossEntropyLoss(ignore_index=sp.pad_id(), label_smoothing=0.05)

    history = []
    t_all = time.perf_counter()

    for epoch in range(1, args.epochs + 1):
        t0 = time.perf_counter()
        tr_loss = run_epoch(model, train_loader, criterion, device, optimizer=optimizer, label=f"E{epoch}")
        va_loss = run_epoch(model, val_loader, criterion, device, optimizer=None, label=f"V{epoch}")
        scheduler.step()
        dt = time.perf_counter() - t0
        history.append({"epoch": epoch, "train_loss": round(tr_loss, 4), "val_loss": round(va_loss, 4), "sec": round(dt, 1)})
        print(f"Epoch {epoch}/{args.epochs} | train_loss={tr_loss:.4f} | val_loss={va_loss:.4f} | time={dt:.1f}s")
        if va_loss < best_val_loss:
            best_val_loss = va_loss
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "model_config": model_config,
                    "val_loss": round(va_loss, 4),
                    "languages": ALL_LANGS,
                },
                ckpt_path,
            )

    total_s = time.perf_counter() - t_all
    ckpt_mb = round(os.path.getsize(ckpt_path) / (1024 * 1024), 2)

    os.makedirs(os.path.dirname(METRICS_JSON), exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_MD), exist_ok=True)
    report_data = {
        "generated_at": datetime.now().isoformat(),
        "checkpoint": ckpt_path,
        "checkpoint_mb": ckpt_mb,
        "spm_model": spm_path,
        "vocab_size": sp.get_piece_size(),
        "parameters": params,
        "train_samples": len(train_samples),
        "val_samples": len(val_samples),
        "languages_covered": ALL_LANGS,
        "best_val_loss": round(best_val_loss, 4),
        "training_seconds": round(total_s, 1),
        "history": history,
    }
    with open(METRICS_JSON, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

    md_lines = [
        "# Multilingual 20-Language Seq2Seq Training Report",
        "",
        f"- **Generated:** {report_data['generated_at']}",
        f"- **Checkpoint:** `{ckpt_path}` (`{ckpt_mb} MB`, `{params:,}` params)",
        f"- **Tokenizer:** Shared SentencePiece Unigram (`{sp.get_piece_size()}` tokens, `byte_fallback=True`, `<2lang>` tags)",
        f"- **Training Corpus:** `{len(train_samples):,}` balanced bidirectional samples (`{len(ALL_LANGS)}` languages)",
        f"- **Best Validation Loss:** `{best_val_loss:.4f}` (completed in `{total_s:.1f}s`)",
        "",
        "## Training Curve",
        "",
        "| Epoch | Train Loss | Val Loss | Duration (s) |",
        "| :---: | ---: | ---: | ---: |",
    ]
    for h in history:
        md_lines.append(f"| {h['epoch']} | {h['train_loss']:.4f} | {h['val_loss']:.4f} | {h['sec']:.1f} |")
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"\nSaved best checkpoint ({ckpt_mb} MB) and report -> {REPORT_MD}")


if __name__ == "__main__":
    main()
