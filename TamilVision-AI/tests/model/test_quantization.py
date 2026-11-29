"""
Unit tests for TamilVision AI Phase 15: Model Quantization & ONNX Acceleration.
Verifies PyTorch INT8 quantization, ONNX export, and ONNX Runtime numerical consistency.
"""

import os
import sys
import pytest
import torch
import numpy as np

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.inference.quantized_engine import ModelQuantizer
from ml.ocr.hwcr.hwcr_model import TamilHWCRResNet

QUANTIZED_DIR = os.path.join(project_root, "ml", "checkpoints", "quantized")
FP32_PATH = os.path.join(project_root, "ml", "checkpoints", "ocr", "best_hwcr_resnet.pt")
INT8_PATH = os.path.join(QUANTIZED_DIR, "tamil_hwcr_resnet_int8.pt")
ONNX_PATH = os.path.join(QUANTIZED_DIR, "tamil_hwcr_resnet.onnx")


@pytest.fixture(scope="module")
def fp32_model():
    model = TamilHWCRResNet(num_classes=156)
    if os.path.exists(FP32_PATH):
        ckpt = torch.load(FP32_PATH, map_location="cpu", weights_only=False)
        state_dict = ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt
        model.load_state_dict(state_dict)
    model.eval()
    return model


def test_quantized_artifacts_exist():
    """Verify both INT8 and ONNX models exist."""
    assert os.path.exists(INT8_PATH), f"INT8 model not found at {INT8_PATH}"
    assert os.path.exists(ONNX_PATH), f"ONNX model not found at {ONNX_PATH}"
    assert os.path.getsize(INT8_PATH) > 0
    assert os.path.getsize(ONNX_PATH) > 0


def test_int8_quantization_inference(fp32_model):
    """Verify PyTorch INT8 dynamic quantized model can be loaded and evaluated."""
    int8_model = ModelQuantizer.quantize_pytorch_dynamic(fp32_model)
    state_dict = torch.load(INT8_PATH, map_location="cpu", weights_only=False)
    int8_model.load_state_dict(state_dict)
    int8_model.eval()
    dummy_input = torch.randn(1, 1, 32, 32)
    with torch.no_grad():
        out = int8_model(dummy_input)
    assert out.shape == (1, 156)
    assert not torch.isnan(out).any()


def test_onnx_runtime_inference():
    """Verify ONNX Runtime inference session executes correctly."""
    session = ModelQuantizer.create_onnx_session(ONNX_PATH)
    input_name = session.get_inputs()[0].name
    dummy_input = np.random.randn(1, 1, 32, 32).astype(np.float32)
    ort_out = session.run(None, {input_name: dummy_input})[0]
    assert ort_out.shape == (1, 156)
    assert not np.isnan(ort_out).any()


def test_onnx_fp32_numerical_consistency(fp32_model):
    """Verify ONNX output matches FP32 PyTorch output within tight tolerance."""
    session = ModelQuantizer.create_onnx_session(ONNX_PATH)
    input_name = session.get_inputs()[0].name

    torch.manual_seed(42)
    test_input = torch.randn(2, 1, 32, 32)
    with torch.no_grad():
        pt_out = fp32_model(test_input).numpy()

    ort_out = session.run(None, {input_name: test_input.numpy()})[0]

    max_diff = np.max(np.abs(pt_out - ort_out))
    assert max_diff < 1e-3, f"Numerical discrepancy {max_diff} exceeded tolerance of 1e-3"


def test_onnx_dynamic_batching():
    """Verify ONNX graph handles dynamic batch sizes (e.g., batch=1, 4, 8)."""
    session = ModelQuantizer.create_onnx_session(ONNX_PATH)
    input_name = session.get_inputs()[0].name

    for batch_size in [1, 4, 8]:
        dummy = np.random.randn(batch_size, 1, 32, 32).astype(np.float32)
        out = session.run(None, {input_name: dummy})[0]
        assert out.shape == (batch_size, 156)
