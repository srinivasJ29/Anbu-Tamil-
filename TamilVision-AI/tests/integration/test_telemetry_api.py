"""
Integration tests for TamilVision AI Phase 19: Prometheus & Telemetry REST Endpoints.
Verifies live HTTP endpoints /metrics, /api/v1/metrics, and /api/v1/tamilvision/telemetry.
"""

import pytest
import requests

BASE_URL = "http://127.0.0.1:8000"


def test_live_prometheus_metrics_endpoint():
    """Verify live GET /metrics returns standard Prometheus plain text."""
    resp = requests.get(f"{BASE_URL}/metrics", timeout=5)
    assert resp.status_code == 200
    assert "text/plain" in resp.headers.get("content-type", "")
    assert "tamilvision_system_cpu_percent" in resp.text
    assert "tamilvision_storage_free_gigabytes" in resp.text


def test_live_apiv1_metrics_alias():
    """Verify live GET /api/v1/metrics alias returns Prometheus metrics."""
    resp = requests.get(f"{BASE_URL}/api/v1/metrics", timeout=5)
    assert resp.status_code == 200
    assert "text/plain" in resp.headers.get("content-type", "")
    assert "tamilvision_requests_total" in resp.text


def test_live_tamilvision_telemetry_json():
    """Verify live GET /api/v1/tamilvision/telemetry returns structured JSON."""
    resp = requests.get(f"{BASE_URL}/api/v1/tamilvision/telemetry", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "uptime_seconds" in data
    assert "system_telemetry" in data
    assert "cpu_percent" in data["system_telemetry"]
    assert "disk_c_free_gb" in data["system_telemetry"]
    assert "stage_latencies_ms" in data
