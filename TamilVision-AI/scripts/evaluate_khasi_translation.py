"""
TamilVision AI - Khasi Translation Model Evaluation Script
Evaluates the trained Khasi bidirectional Seq2Seq checkpoint on held-out test pairs
and generates docs/KHASI_TRAINING_REPORT.md.
"""

import json
import os
import sys
import time
from datetime import datetime

import torch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.translation.evaluation.metrics import TranslationEvaluator
from ml.translation.inference.khasi_translator import KhasiBidirectionalTranslator

PROCESSED_DIR = r"D:\TamilVision-AI-Data\khasi\processed"
CKPT_DIR = os.path.join(PROJECT_ROOT, "ml", "checkpoints", "translation", "khasi")
REPORT_MD = os.path.join(PROJECT_ROOT, "docs", "KHASI_TRAINING_REPORT.md")


def main():
    ckpt_path = os.path.join(CKPT_DIR, "best_khasi_seq2seq.pt")
    tok_path = os.path.join(CKPT_DIR, "khasi_bpe_tokenizer.json")
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    val_loss = ckpt.get("val_loss", 0.0)
    cfg = ckpt.get("model_config", {})

    translator = KhasiBidirectionalTranslator(ckpt_path, tok_path, device="cpu")
    params = sum(p.numel() for p in translator.model.parameters())

    test_rows = []
    with open(os.path.join(PROCESSED_DIR, "khasi_test.jsonl"), "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                test_rows.append(json.loads(line))
            if len(test_rows) >= 120:
                break

    hyps, refs, lats = [], [], []
    samples = []
    for row in test_rows:
        t0 = time.perf_counter()
        pred = translator.translate(row["raw_source"], direction=row["direction"], max_length=32)
        lats.append(time.perf_counter() - t0)
        hyps.append(pred)
        refs.append(row["target_text"])
        if len(samples) < 6:
            samples.append({
                "direction": row["direction"],
                "source": row["raw_source"],
                "reference": row["target_text"],
                "predicted": pred,
            })

    metrics = TranslationEvaluator.evaluate_all(hyps, refs, lats)
    print("Evaluated Khasi Checkpoint:", json.dumps(metrics, indent=2))
    print("Val Loss:", round(float(val_loss), 4))

    lines = [
        "# Khasi Bidirectional Translation Model Report",
        "",
        f"- **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Checkpoint:** `ml/checkpoints/translation/khasi/best_khasi_seq2seq.pt` ({params:,} params)",
        f"- **Architecture:** `TamilSeq2SeqTransformer` (d_model={cfg.get('d_model')}, layers={cfg.get('num_encoder_layers')})",
        f"- **Tokenizer:** `KhasiSubwordTokenizer` ({len(translator.tokenizer)} BPE tokens, Latin + Khasi diacritics `ï`, `ñ`)",
        f"- **Best Validation Loss:** {float(val_loss):.4f}",
        f"- **Held-Out Test Metrics (120 bidirectional samples):** SacreBLEU `{metrics['sacrebleu']}`, chrF++ `{metrics['chrf2']}`, Token F1 `{metrics['token_overlap_f1']}%`, Mean Latency `{metrics.get('mean_latency_ms', 0)}ms`",
        "",
        "## Sample Predictions",
        "",
        "| Direction | Source | Reference | Model Prediction |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for s in samples:
        lines.append(f"| `{s['direction']}` | {s['source'][:50]} | {s['reference'][:50]} | {s['predicted'][:50]} |")

    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Report saved -> {REPORT_MD}")


if __name__ == "__main__":
    main()
