"""
TamilVision AI - Phase 19: Enterprise Telemetry & Prometheus Metrics Engine
Collects granular per-stage latency metrics, throughput, cache hit ratios,
and system resource utilization with standard Prometheus scraping support.
"""

import os
import shutil
import sys
import threading
import time
from collections import defaultdict
from typing import Any, Dict, List, Optional
import psutil

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


class MetricsCollector:
    """
    Thread-safe Metrics & Telemetry Accumulator for TamilVision AI.
    Tracks request rates, latency distributions, cache efficiency,
    and system resource utilization.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(MetricsCollector, cls).__new__(cls)
                cls._instance._init_metrics()
            return cls._instance

    def _init_metrics(self):
        self._mutex = threading.Lock()
        self.start_time = time.time()

        # Request Counters: (endpoint, status_code) -> count
        self.requests_total = defaultdict(int)

        # Stage Latency Histograms: stage_name -> list of latencies (ms)
        self.stage_latencies = defaultdict(list)

        # Cache Counters: cache_type -> {'hits': int, 'misses': int}
        self.cache_stats = defaultdict(lambda: {"hits": 0, "misses": 0})

    def record_request(self, endpoint: str, status_code: int, duration_ms: float):
        """Records an HTTP request outcome and total response latency."""
        with self._mutex:
            key = (endpoint, status_code)
            self.requests_total[key] += 1
            self.stage_latencies["request_total"].append(duration_ms)
            if len(self.stage_latencies["request_total"]) > 2000:
                self.stage_latencies["request_total"].pop(0)

    def record_stage(self, stage_name: str, duration_ms: float):
        """
        Records duration for a specific pipeline stage
        (e.g., 'ocr_inference', 'seq2seq_translation', 'kural_matcher', 'voice_tts', 'dla_pdf').
        """
        with self._mutex:
            self.stage_latencies[stage_name].append(duration_ms)
            if len(self.stage_latencies[stage_name]) > 1000:
                self.stage_latencies[stage_name].pop(0)

    def record_cache(self, cache_type: str, hit: bool):
        """Records a cache hit or miss event."""
        with self._mutex:
            if hit:
                self.cache_stats[cache_type]["hits"] += 1
            else:
                self.cache_stats[cache_type]["misses"] += 1

    @staticmethod
    def _compute_stats(values: List[float]) -> Dict[str, float]:
        if not values:
            return {"count": 0, "mean_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0}
        arr = sorted(values)
        count = len(arr)
        mean_val = float(sum(arr) / count)
        p50 = float(arr[int(count * 0.50)])
        p95 = float(arr[min(int(count * 0.95), count - 1)])
        return {
            "count": count,
            "mean_ms": round(mean_val, 2),
            "p50_ms": round(p50, 2),
            "p95_ms": round(p95, 2)
        }

    def get_system_telemetry(self) -> Dict[str, Any]:
        """Collects real-time host system resource metrics."""
        cpu_percent = psutil.cpu_percent(interval=None)
        virtual_mem = psutil.virtual_memory()

        disk_c = shutil.disk_usage("C:")
        disk_c_free_gb = round(disk_c.free / (1024 ** 3), 2)

        disk_d_free_gb = None
        if os.path.exists("D:"):
            try:
                disk_d = shutil.disk_usage("D:")
                disk_d_free_gb = round(disk_d.free / (1024 ** 3), 2)
            except Exception:
                pass

        return {
            "cpu_percent": cpu_percent,
            "memory_percent": virtual_mem.percent,
            "memory_used_mb": round(virtual_mem.used / (1024 ** 2), 1),
            "memory_total_mb": round(virtual_mem.total / (1024 ** 2), 1),
            "disk_c_free_gb": disk_c_free_gb,
            "disk_d_free_gb": disk_d_free_gb
        }

    def get_summary(self) -> Dict[str, Any]:
        """Returns JSON telemetry dashboard summary."""
        with self._mutex:
            uptime_seconds = int(time.time() - self.start_time)
            total_reqs = sum(self.requests_total.values())

            requests_by_endpoint = {}
            for (ep, code), cnt in self.requests_total.items():
                ep_key = f"{ep} [{code}]"
                requests_by_endpoint[ep_key] = cnt

            stage_breakdown = {}
            for stage, vals in self.stage_latencies.items():
                stage_breakdown[stage] = self._compute_stats(vals)

            cache_summary = {}
            for c_type, stats in self.cache_stats.items():
                hits = stats["hits"]
                misses = stats["misses"]
                total = hits + misses
                ratio = round((hits / total * 100), 1) if total > 0 else 0.0
                cache_summary[c_type] = {
                    "hits": hits,
                    "misses": misses,
                    "hit_ratio_percent": ratio
                }

        return {
            "status": "healthy",
            "uptime_seconds": uptime_seconds,
            "total_requests": total_reqs,
            "requests_by_endpoint": requests_by_endpoint,
            "stage_latencies_ms": stage_breakdown,
            "cache_efficiency": cache_summary,
            "system_telemetry": self.get_system_telemetry()
        }

    def format_prometheus(self) -> str:
        """
        Formats internal metrics into standard Prometheus exposition format (version 0.0.4).
        """
        lines = []
        summary = self.get_summary()

        # 1. Total Requests
        lines.append("# HELP tamilvision_requests_total Total number of HTTP requests processed")
        lines.append("# TYPE tamilvision_requests_total counter")
        with self._mutex:
            for (ep, code), cnt in self.requests_total.items():
                lines.append(f'tamilvision_requests_total{{endpoint="{ep}",status="{code}"}} {cnt}')
            if not self.requests_total:
                lines.append('tamilvision_requests_total{endpoint="none",status="200"} 0')

        # 2. Stage Latencies
        lines.append("\n# HELP tamilvision_stage_duration_seconds Pipeline stage processing latency")
        lines.append("# TYPE tamilvision_stage_duration_seconds gauge")
        for stage, stats in summary["stage_latencies_ms"].items():
            mean_sec = stats["mean_ms"] / 1000.0
            p95_sec = stats["p95_ms"] / 1000.0
            lines.append(f'tamilvision_stage_duration_seconds{{stage="{stage}",quantile="0.50"}} {stats["p50_ms"] / 1000.0:.4f}')
            lines.append(f'tamilvision_stage_duration_seconds{{stage="{stage}",quantile="0.95"}} {p95_sec:.4f}')
            lines.append(f'tamilvision_stage_duration_seconds{{stage="{stage}",metric="mean"}} {mean_sec:.4f}')

        # 3. Cache Stats
        lines.append("\n# HELP tamilvision_cache_events_total Cache hit and miss events")
        lines.append("# TYPE tamilvision_cache_events_total counter")
        for c_type, stats in summary["cache_efficiency"].items():
            lines.append(f'tamilvision_cache_events_total{{type="{c_type}",result="hit"}} {stats["hits"]}')
            lines.append(f'tamilvision_cache_events_total{{type="{c_type}",result="miss"}} {stats["misses"]}')

        # 4. Host Resource Telemetry
        sys_tel = summary["system_telemetry"]
        lines.append("\n# HELP tamilvision_system_cpu_percent System CPU usage percent")
        lines.append("# TYPE tamilvision_system_cpu_percent gauge")
        lines.append(f"tamilvision_system_cpu_percent {sys_tel['cpu_percent']}")

        lines.append("\n# HELP tamilvision_system_memory_percent System memory usage percent")
        lines.append("# TYPE tamilvision_system_memory_percent gauge")
        lines.append(f"tamilvision_system_memory_percent {sys_tel['memory_percent']}")

        lines.append("\n# HELP tamilvision_storage_free_gigabytes Free disk storage space")
        lines.append("# TYPE tamilvision_storage_free_gigabytes gauge")
        lines.append(f'tamilvision_storage_free_gigabytes{{drive="C"}} {sys_tel["disk_c_free_gb"]}')
        if sys_tel["disk_d_free_gb"] is not None:
            lines.append(f'tamilvision_storage_free_gigabytes{{drive="D"}} {sys_tel["disk_d_free_gb"]}')

        lines.append("\n# HELP tamilvision_uptime_seconds Application uptime in seconds")
        lines.append("# TYPE tamilvision_uptime_seconds counter")
        lines.append(f"tamilvision_uptime_seconds {summary['uptime_seconds']}\n")

        return "\n".join(lines)


# Global singleton instance
collector = MetricsCollector()
