"""
TamilVision AI - Phase 15: Model Quantization & ONNX Inference Acceleration Engine
Supports PyTorch INT8 dynamic quantization and ONNX Runtime execution for edge and CPU acceleration.
"""

import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import onnx
import onnxruntime as ort
import torch
import torch.nn as nn

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


class ModelQuantizer:
    """
    Exports PyTorch models to INT8 dynamically quantized models and optimized ONNX computational graphs.
    """

    @staticmethod
    def quantize_pytorch_dynamic(model: nn.Module) -> nn.Module:
        """
        Applies PyTorch dynamic INT8 quantization to Linear layers,
        reducing model memory footprint by ~70% and accelerating CPU matrix multiplication.
        """
        model.eval()
        try:
            quantized = torch.ao.quantization.quantize_dynamic(
                model, {nn.Linear}, dtype=torch.qint8
            )
        except Exception:
            quantized = torch.quantization.quantize_dynamic(
                model, {nn.Linear}, dtype=torch.qint8
            )
        return quantized

    @staticmethod
    def export_to_onnx(
        model: nn.Module,
        dummy_input: torch.Tensor,
        onnx_path: str,
        input_names: Optional[List[str]] = None,
        output_names: Optional[List[str]] = None,
        dynamic_axes: Optional[Dict] = None
    ) -> str:
        """
        Exports a PyTorch module to an ONNX graph file and validates its graph schema.
        """
        model.eval()
        os.makedirs(os.path.dirname(os.path.abspath(onnx_path)), exist_ok=True)

        if input_names is None:
            input_names = ["input"]
        if output_names is None:
            output_names = ["output"]

        torch.onnx.export(
            model,
            dummy_input,
            onnx_path,
            export_params=True,
            opset_version=17,
            do_constant_folding=True,
            input_names=input_names,
            output_names=output_names,
            dynamic_axes=dynamic_axes
        )

        # Validate ONNX graph integrity
        onnx_model = onnx.load(onnx_path)
        onnx.checker.check_model(onnx_model)
        return onnx_path

    @staticmethod
    def create_onnx_session(onnx_path: str) -> ort.InferenceSession:
        """
        Creates an optimized ONNX Runtime inference session for CPU.
        """
        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.intra_op_num_threads = 4
        session = ort.InferenceSession(onnx_path, sess_options=opts, providers=["CPUExecutionProvider"])
        return session

    @classmethod
    def benchmark_inference(
        cls,
        model_or_session: Union[nn.Module, ort.InferenceSession],
        dummy_input: Union[torch.Tensor, np.ndarray],
        is_onnx: bool = False,
        warmup_runs: int = 10,
        eval_runs: int = 50
    ) -> Dict[str, float]:
        """
        Benchmarks inference latency, percentiles, and throughput.
        """
        # Warmup
        for _ in range(warmup_runs):
            if is_onnx:
                inp_name = model_or_session.get_inputs()[0].name
                inp_arr = dummy_input if isinstance(dummy_input, np.ndarray) else dummy_input.numpy()
                _ = model_or_session.run(None, {inp_name: inp_arr})
            else:
                with torch.no_grad():
                    _ = model_or_session(dummy_input)

        latencies = []
        for _ in range(eval_runs):
            t0 = time.perf_counter()
            if is_onnx:
                inp_name = model_or_session.get_inputs()[0].name
                inp_arr = dummy_input if isinstance(dummy_input, np.ndarray) else dummy_input.numpy()
                _ = model_or_session.run(None, {inp_name: inp_arr})
            else:
                with torch.no_grad():
                    _ = model_or_session(dummy_input)
            lat = (time.perf_counter() - t0) * 1000.0
            latencies.append(lat)

        latencies.sort()
        mean_lat = sum(latencies) / len(latencies)
        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[min(int(len(latencies) * 0.95), len(latencies) - 1)]
        throughput = 1000.0 / max(0.01, mean_lat)

        return {
            "mean_latency_ms": round(mean_lat, 3),
            "p50_latency_ms": round(p50, 3),
            "p95_latency_ms": round(p95, 3),
            "throughput_qps": round(throughput, 1)
        }
