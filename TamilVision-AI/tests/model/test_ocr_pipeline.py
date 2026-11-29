"""
Comprehensive Unit & Pipeline Test Suite for Phase 4 OCR Data Engineering
Tests:
1. Tamil vocabulary initialization, encoding, decoding, and CTC collapse.
2. Image enhancement, deskewing, and binarization.
3. Line segmentation on acquired diverse document pages.
4. PyTorch Dataset loading and variable-length CTC collate function.
"""

import os
import sys
import numpy as np
import cv2
import torch
from torch.utils.data import DataLoader

# Add project root to sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, BASE_DIR)

from ml.ocr.recognition.vocab import TamilVocabulary
from ml.ocr.preprocessing.image_enhancement import (
    deskew_image,
    remove_shadows_and_normalize,
    preprocess_document_for_ocr,
)
from ml.ocr.detection.line_segmentation import segment_text_lines
from ml.ocr.preprocessing.dataset_loader import (
    TamilLineDataset,
    ctc_collate_fn,
    resize_and_pad_line,
)


def test_tamil_vocabulary():
    print("\n--- TEST 1: Tamil Vocabulary & CTC Encoding ---")
    vocab = TamilVocabulary()
    print(f"Total vocabulary size: {len(vocab)} tokens")

    vocab_file = os.path.join(BASE_DIR, "data", "metadata", "tamil_vocab.json")
    vocab.save(vocab_file)
    print(f"[✓] Saved vocabulary to {vocab_file}")

    test_words = [
        "அகர முதல எழுத்தெல்லாம்",
        "தமிழ்நாடு",
        "செயற்கை நுண்ணறிவு 2026",
        "ஸ்ரீ ராமஜெயம்",
    ]

    for text in test_words:
        encoded = vocab.encode(text)
        decoded = vocab.decode(encoded, collapse_ctc=False)
        # Test CTC greedy collapse with blanks inserted
        ctc_stream = []
        for idx in encoded:
            ctc_stream.append(idx)
            ctc_stream.append(idx)  # duplicate
            ctc_stream.append(0)    # blank
        ctc_decoded = vocab.decode(ctc_stream, collapse_ctc=True)

        assert decoded == text, f"Mismatch: expected '{text}', got '{decoded}'"
        assert ctc_decoded == text, f"CTC Collapse mismatch: expected '{text}', got '{ctc_decoded}'"
        print(f"  [✓] Verified text: '{text}' -> {len(encoded)} tokens -> Perfect Roundtrip")


def test_image_enhancement():
    print("\n--- TEST 2: Image Enhancement & Deskew ---")
    # Generate synthetic skewed document image with text
    canvas = np.full((200, 600), 255, dtype=np.uint8)
    cv2.putText(canvas, "TAMIL OCR TEST", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 0, 3)

    # Rotate by -5 degrees
    M = cv2.getRotationMatrix2D((300, 100), -5.0, 1.0)
    skewed = cv2.warpAffine(canvas, M, (600, 200), borderValue=255)

    # Test deskew
    deskewed, est_angle = deskew_image(skewed)
    print(f"  Synthetic skew: -5.0 deg | Detected correction angle: {est_angle:.2f} deg")

    # Test shadow removal
    shadow_gradient = np.tile(np.linspace(100, 255, 600, dtype=np.uint8), (200, 1))
    noisy_img = cv2.addWeighted(canvas, 0.5, shadow_gradient, 0.5, 0)
    cleaned = remove_shadows_and_normalize(noisy_img)
    assert cleaned is not None
    print(f"  [✓] Shadow normalization completed (mean intensity: {np.mean(cleaned):.1f})")


def test_line_segmentation():
    print("\n--- TEST 3: Text Line Segmentation on Real Benchmark Images ---")
    diverse_dir = os.path.join(BASE_DIR, "data", "raw", "ocr", "tamil_ocr_benchmark", "diverse_pages")
    if not os.path.exists(diverse_dir):
        # Check D: storage root
        diverse_dir = "D:\\TamilVision-AI-Data\\raw\\ocr\\tamil_ocr_benchmark\\diverse_pages"

    test_imgs = [f for f in os.listdir(diverse_dir) if f.endswith((".tif", ".png", ".jpg"))] if os.path.exists(diverse_dir) else []

    if test_imgs:
        sample_img_path = os.path.join(diverse_dir, test_imgs[0])
        prep = preprocess_document_for_ocr(sample_img_path)
        lines = segment_text_lines(prep["binary"])
        print(f"  Document '{test_imgs[0]}':")
        print(f"    Detected skew angle: {prep['skew_angle']:.2f} deg")
        print(f"    Extracted text lines: {len(lines)}")
        for l in lines[:3]:
            print(f"      - Line {l['line_index']} bounding box: {l['bbox']} (crop shape: {l['line_crop'].shape})")
        assert len(lines) > 0, "No lines segmented"
    else:
        print("  [!] No diverse images found locally; testing with synthetic multi-line block.")
        synthetic_doc = np.full((300, 500), 255, dtype=np.uint8)
        cv2.putText(synthetic_doc, "Line One Text", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        cv2.putText(synthetic_doc, "Line Two Text", (20, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        cv2.putText(synthetic_doc, "Line Three Text", (20, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        lines = segment_text_lines(synthetic_doc)
        print(f"    Extracted lines from synthetic document: {len(lines)}")
        assert len(lines) == 3

    print("  [✓] Text line segmentation verified.")


def test_pytorch_dataset_and_dataloader():
    print("\n--- TEST 4: PyTorch Dataset & CTC DataLoader Batching ---")
    train_manifest = os.path.join(BASE_DIR, "data", "train", "ocr_train.jsonl")
    if not os.path.exists(train_manifest):
        print("  [!] Train manifest not found, skipping batch test.")
        return False

    vocab = TamilVocabulary()
    dataset = TamilLineDataset(train_manifest, vocab=vocab, target_height=32, max_width=512)
    print(f"  Loaded dataset with {len(dataset)} line samples.")

    loader = DataLoader(dataset, batch_size=4, shuffle=True, collate_fn=ctc_collate_fn)
    sample_batch = next(iter(loader))

    print(f"  Batch Shapes:")
    print(f"    Images tensor: {sample_batch['images'].shape} (dtype: {sample_batch['images'].dtype})")
    print(f"    Valid widths: {sample_batch['valid_widths'].tolist()}")
    print(f"    Target lengths: {sample_batch['target_lengths'].tolist()}")
    print(f"    Targets tensor shape: {sample_batch['targets'].shape}")
    print(f"    Sample line text: '{sample_batch['texts'][0]}'")

    assert sample_batch["images"].shape == (4, 1, 32, 512)
    assert sample_batch["target_lengths"].shape[0] == 4
    assert sample_batch["targets"].sum() > 0

    print("  [✓] PyTorch dataset loading & CTC batch collation verified.")


def main():
    print("=" * 70)
    print("TAMILVISION AI - PHASE 4 OCR PIPELINE INTEGRATION TEST")
    print("=" * 70)

    t1 = test_tamil_vocabulary()
    t2 = test_image_enhancement()
    t3 = test_line_segmentation()
    t4 = test_pytorch_dataset_and_dataloader()

    print("\n" + "=" * 70)
    if t1 and t2 and t3 and t4:
        print("[✓✓✓] ALL PHASE 4 OCR DATA ENGINEERING TESTS PASSED")
    else:
        print("[✗] Some tests failed.")
    print("=" * 70)


if __name__ == "__main__":
    main()
