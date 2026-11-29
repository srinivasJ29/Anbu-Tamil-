"""
TamilVision AI - Phase 18: Quality & Regression Gate
Validates core model fidelity, vocabulary consistency, ONNX numerical parity,
and Thirukkural matcher recall against baseline enterprise thresholds.
Fails with non-zero exit code if any quality gate is breached.
"""

import json
import os
import sys
import time
import numpy as np
import torch

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.ocr.recognition.vocab import TamilVocabulary
from ml.ocr.hwcr.hwcr_vocab import TamilHWCRVocab
from ml.translation.thirukkural_engine import ThirukkuralEngine
from ml.inference.quantized_engine import ModelQuantizer
from ml.ocr.hwcr.hwcr_model import TamilHWCRResNet

# Threshold Standards
THRESHOLDS = {
    "min_tamil_vocab_size": 76,
    "min_hwcr_vocab_size": 156,
    "required_thirukkural_couplets": 1330,
    "max_onnx_numerical_discrepancy": 1e-3,
    "max_hwcr_cpu_latency_ms": 15.0,  # Baseline is ~4.0 ms PyTorch, ~0.8 ms ONNX
    "min_kural_exact_recall": 1.0     # Must achieve 100% exact match
}


def test_vocab_integrity():
    print("[1/5] Checking Vocabulary & Tokenizer Integrity...")
    vocab = TamilVocabulary()
    if len(vocab) < THRESHOLDS["min_tamil_vocab_size"]:
        raise AssertionError(f"Tamil OCR vocab size {len(vocab)} below threshold {THRESHOLDS['min_tamil_vocab_size']}")

    hwcr_vocab = TamilHWCRVocab()
    if len(hwcr_vocab) < THRESHOLDS["min_hwcr_vocab_size"]:
        raise AssertionError(f"HWCR vocab size {len(hwcr_vocab)} below threshold {THRESHOLDS['min_hwcr_vocab_size']}")

    print(f"   [PASS] OCR Vocab ({len(vocab)} tokens) & HWCR Vocab ({len(hwcr_vocab)} classes) intact.")


def test_corpus_integrity():
    print("[2/5] Checking Thirukkural Literary Corpus...")
    engine = ThirukkuralEngine()
    total_couplets = len(engine.kurals)
    if total_couplets != THRESHOLDS["required_thirukkural_couplets"]:
        raise AssertionError(f"Found {total_couplets} couplets, expected exactly {THRESHOLDS['required_thirukkural_couplets']}")

    # Validate couplet 1
    kural_1 = engine.get_by_id(1)
    if not kural_1 or "அகர முதல" not in kural_1["line1"]:
        raise AssertionError("Couplet 1 content mismatch")

    # Validate exact lookup recall
    test_samples = [
        ("அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.", 1),
        ("கற்றதனால் ஆய பயனென்கொல் வாலறிவன் நற்றாள் தொழாஅர் எனின்.", 2),
        ("துப்பார்க்குத் துப்பாய துப்பாக்கித் துப்பார்க்குத் துப்பாய தூஉம் மழை.", 12)
    ]
    for text, expected_id in test_samples:
        match = engine.match_couplet(text)
        if not match or match["kural_no"] != expected_id:
            raise AssertionError(f"Couplet exact match failed for: {text} (got {match})")

    print(f"   [PASS] Thirukkural Corpus (1,330 couplets) & 100% exact recall verified.")


def test_onnx_numerical_parity():
    print("[3/5] Checking ONNX vs PyTorch Numerical Consistency Gate...")
    quant_dir = os.path.join(project_root, "ml", "checkpoints", "quantized")
    onnx_path = os.path.join(quant_dir, "tamil_hwcr_resnet.onnx")
    fp32_path = os.path.join(project_root, "ml", "checkpoints", "ocr", "best_hwcr_resnet.pt")

    if not os.path.exists(onnx_path):
        raise FileNotFoundError(f"ONNX model missing at {onnx_path}")

    model = TamilHWCRResNet(num_classes=156)
    if os.path.exists(fp32_path):
        ckpt = torch.load(fp32_path, map_location="cpu", weights_only=False)
        state_dict = ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt
        model.load_state_dict(state_dict)
    model.eval()

    session = ModelQuantizer.create_onnx_session(onnx_path)
    input_name = session.get_inputs()[0].name

    torch.manual_seed(999)
    test_tensor = torch.randn(4, 1, 32, 32, dtype=torch.float32)
    with torch.no_grad():
        pt_out = model(test_tensor).numpy()

    ort_out = session.run(None, {input_name: test_tensor.numpy()})[0]
    max_diff = float(np.max(np.abs(pt_out - ort_out)))

    if max_diff > THRESHOLDS["max_onnx_numerical_discrepancy"]:
        raise AssertionError(f"ONNX discrepancy {max_diff:.6f} exceeded threshold {THRESHOLDS['max_onnx_numerical_discrepancy']}")

    print(f"   [PASS] Max discrepancy: {max_diff:.8f} (< {THRESHOLDS['max_onnx_numerical_discrepancy']}).")


def test_inference_latency_gate():
    print("[4/5] Checking Inference Latency Quality Gate...")
    quant_dir = os.path.join(project_root, "ml", "checkpoints", "quantized")
    onnx_path = os.path.join(quant_dir, "tamil_hwcr_resnet.onnx")

    session = ModelQuantizer.create_onnx_session(onnx_path)
    input_name = session.get_inputs()[0].name
    dummy = np.random.randn(1, 1, 32, 32).astype(np.float32)

    # Warmup
    for _ in range(5):
        session.run(None, {input_name: dummy})

    latencies = []
    for _ in range(30):
        t0 = time.perf_counter()
        session.run(None, {input_name: dummy})
        latencies.append((time.perf_counter() - t0) * 1000)

    mean_latency = float(np.mean(latencies))
    if mean_latency > THRESHOLDS["max_hwcr_cpu_latency_ms"]:
        raise AssertionError(f"Inference latency {mean_latency:.2f} ms exceeded threshold {THRESHOLDS['max_hwcr_cpu_latency_ms']} ms")

    print(f"   [PASS] Mean Latency: {mean_latency:.3f} ms (Threshold: < {THRESHOLDS['max_hwcr_cpu_latency_ms']} ms).")


def test_bilingual_voice_gate():
    print("[5/5] Checking Bilingual Voice & TTS Cache Gate...")
    from ml.audio.tts_engine import BilingualTTSEngine
    engine = BilingualTTSEngine()

    # Test auto detection
    assert engine.detect_language("வணக்கம்") == "ta"
    assert engine.detect_language("Good morning") == "en"

    # Test cache path determinism
    cp1 = engine._get_cache_path("அகர முதல", "ta")
    cp2 = engine._get_cache_path("அகர முதல", "ta")
    assert cp1 == cp2, "Cache key calculation must be deterministic"
    print(f"   [PASS] Voice engine language classifier & SHA-256 caching validated.")


def main():
    print("=" * 70)
    print("TamilVision AI - CI/CD Quality Gate & Regression Validator")
    print("=" * 70)
    start_time = time.perf_counter()

    try:
        test_vocab_integrity()
        test_corpus_integrity()
        test_onnx_numerical_parity()
        test_inference_latency_gate()
        test_bilingual_voice_gate()

        elapsed = time.perf_counter() - start_time
        print("=" * 70)
        print(f"[SUCCESS] All 5 Quality Gates PASSED in {elapsed:.2f} seconds! Zero Regressions.")
        print("=" * 70)
        sys.exit(0)
    except Exception as e:
        print("\n" + "!" * 70)
        print(f"[FAILED] Quality Gate Breached: {e}")
        print("!" * 70)
        sys.exit(1)


if __name__ == "__main__":
    main()
