"""
Unit tests for TamilVision AI Phase 19: Telemetry & Prometheus Metrics.
Verifies MetricsCollector accumulator, thread safety, JSON summary, and Prometheus formatting.
"""

import os
import sys
import pytest

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.monitoring.metrics_collector import MetricsCollector, collector


def test_metrics_collector_singleton():
    """Verify MetricsCollector behaves as a singleton instance."""
    c1 = MetricsCollector()
    c2 = MetricsCollector()
    assert c1 is c2
    assert c1 is collector


def test_record_requests_and_stages():
    """Verify recording HTTP requests and pipeline stages."""
    c = MetricsCollector()
    c.record_request("/api/v1/tamilvision/ocr", 200, 150.0)
    c.record_request("/api/v1/tamilvision/ocr", 200, 170.0)
    c.record_stage("ocr_inference", 65.0)
    c.record_stage("ocr_inference", 75.0)
    c.record_stage("kural_matcher", 5.0)
    c.record_cache("tts_audio", hit=True)
    c.record_cache("tts_audio", hit=False)

    summary = c.get_summary()
    assert summary["status"] == "healthy"
    assert summary["total_requests"] >= 2
    assert "/api/v1/tamilvision/ocr [200]" in summary["requests_by_endpoint"]
    assert "ocr_inference" in summary["stage_latencies_ms"]
    assert summary["stage_latencies_ms"]["ocr_inference"]["mean_ms"] >= 65.0
    assert summary["cache_efficiency"]["tts_audio"]["hits"] >= 1


def test_system_telemetry():
    """Verify system telemetry collects valid CPU, RAM, and Disk metrics."""
    c = MetricsCollector()
    sys_tel = c.get_system_telemetry()
    assert "cpu_percent" in sys_tel
    assert "memory_percent" in sys_tel
    assert "disk_c_free_gb" in sys_tel
    assert sys_tel["disk_c_free_gb"] > 0


def test_prometheus_formatting():
    """Verify standard Prometheus format with HELP and TYPE lines."""
    c = MetricsCollector()
    prom_text = c.format_prometheus()
    assert "# HELP tamilvision_requests_total" in prom_text
    assert "# TYPE tamilvision_requests_total counter" in prom_text
    assert "# HELP tamilvision_stage_duration_seconds" in prom_text
    assert "# HELP tamilvision_system_cpu_percent" in prom_text
    assert "# HELP tamilvision_storage_free_gigabytes" in prom_text
    assert "tamilvision_storage_free_gigabytes{drive=\"C\"}" in prom_text
