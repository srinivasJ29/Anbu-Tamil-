import { useEffect, useState } from 'react';
import { Activity, X, RefreshCw, Cpu, Server, HardDrive, Clock, BarChart2 } from 'lucide-react';
import { telemetryApi } from '../api/telemetry';
import type { TelemetryData } from '../api/types';

interface TelemetryModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function TelemetryModal({ isOpen, onClose }: TelemetryModalProps) {
  const [data, setData] = useState<TelemetryData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTelemetry = async () => {
    try {
      setLoading(true);
      const json = await telemetryApi.getTelemetry();
      setData(json);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Telemetry unavailable');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchTelemetry();
      const interval = setInterval(fetchTelemetry, 3000);
      return () => clearInterval(interval);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const formatUptime = (secs: number) => {
    const d = Math.floor(secs / 86400);
    const h = Math.floor((secs % 86400) / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = secs % 60;
    if (d > 0) return `${d}d ${h}h ${m}m`;
    if (h > 0) return `${h}h ${m}m ${s}s`;
    return `${m}m ${s}s`;
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="telemetry-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
    >
      <div className="relative flex max-h-[90vh] w-full max-w-4xl flex-col rounded-3xl border border-[var(--mist)] bg-[var(--card-bg)] shadow-2xl overflow-hidden text-[var(--ink)]">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[var(--mist)] px-6 py-4 bg-[var(--surface-raised)]">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[var(--ink)] text-[var(--bg)]">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 id="telemetry-title" className="text-base font-bold uppercase tracking-wider text-[var(--ink)]">
                  System Observability & Telemetry
                </h2>
                <span className="flex items-center gap-1.5 rounded-full border border-[var(--mist)] bg-[var(--bg)] px-2.5 py-0.5 text-[10px] font-semibold text-[var(--ink)]">
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--ink)] animate-pulse" />
                  Live Feed
                </span>
              </div>
              <p className="text-xs text-[var(--steel)]">
                Prometheus exporter metrics, memory utilization, and pipeline latency percentiles
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={fetchTelemetry}
              disabled={loading}
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--mist)] text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--mist)]/20 transition disabled:opacity-50"
              aria-label="Refresh Telemetry"
              title="Refresh Telemetry"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
            <button
              onClick={onClose}
              aria-label="Close modal"
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--mist)] text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--mist)]/20 transition"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Content Body */}
        <div className="overflow-y-auto p-6 space-y-6">
          {error && (
            <div className="rounded-2xl border border-[var(--mist)] bg-[var(--bg)] p-4 text-xs text-[var(--steel)]">
              <span className="font-semibold text-[var(--ink)]">Notice:</span> {error}
            </div>
          )}

          {data && (
            <>
              {/* High-level KPIs */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4">
                  <div className="flex items-center gap-2 text-xs text-[var(--steel)] mb-1">
                    <Clock className="h-3.5 w-3.5" />
                    <span>Uptime</span>
                  </div>
                  <div className="text-xl font-bold tracking-tight text-[var(--ink)]">
                    {formatUptime(data.uptime_seconds)}
                  </div>
                  <p className="text-[10px] text-[var(--steel)] mt-0.5">Continuous service availability</p>
                </div>

                <div className="rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4">
                  <div className="flex items-center gap-2 text-xs text-[var(--steel)] mb-1">
                    <BarChart2 className="h-3.5 w-3.5" />
                    <span>Total Requests</span>
                  </div>
                  <div className="text-xl font-bold tracking-tight text-[var(--ink)]">
                    {data.total_requests}
                  </div>
                  <p className="text-[10px] text-[var(--steel)] mt-0.5">Stimulated & live transactions</p>
                </div>

                <div className="rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4">
                  <div className="flex items-center gap-2 text-xs text-[var(--steel)] mb-1">
                    <Cpu className="h-3.5 w-3.5" />
                    <span>CPU Load</span>
                  </div>
                  <div className="text-xl font-bold tracking-tight text-[var(--ink)]">
                    {data.system_telemetry.cpu_percent}%
                  </div>
                  <p className="text-[10px] text-[var(--steel)] mt-0.5">Host processor utilization</p>
                </div>

                <div className="rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4">
                  <div className="flex items-center gap-2 text-xs text-[var(--steel)] mb-1">
                    <Server className="h-3.5 w-3.5" />
                    <span>RAM Allocated</span>
                  </div>
                  <div className="text-xl font-bold tracking-tight text-[var(--ink)]">
                    {Math.round(data.system_telemetry.memory_used_mb)} MB
                  </div>
                  <p className="text-[10px] text-[var(--steel)] mt-0.5">{data.system_telemetry.memory_percent}% of system memory</p>
                </div>
              </div>

              {/* Host Storage Protection */}
              <div className="rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-5">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--ink)] mb-3">
                  <HardDrive className="h-4 w-4" />
                  <span>Disk Storage & Weight Partitioning</span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-xl border border-[var(--mist)] bg-[var(--bg)] p-3">
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-semibold text-[var(--ink)]">Drive C: (OS & Application)</span>
                      <span className="text-[var(--steel)] font-mono">{data.system_telemetry.disk_c_free_gb} GB Free</span>
                    </div>
                    <p className="text-[11px] text-[var(--steel)]">Storage guard threshold active</p>
                  </div>
                  <div className="rounded-xl border border-[var(--mist)] bg-[var(--bg)] p-3">
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-semibold text-[var(--ink)]">Drive D: (Models & Data)</span>
                      <span className="text-[var(--steel)] font-mono">{data.system_telemetry.disk_d_free_gb ?? 'N/A'} GB Free</span>
                    </div>
                    <p className="text-[11px] text-[var(--steel)]">Holds PyTorch, EasyOCR & ONNX weights</p>
                  </div>
                </div>
              </div>

              {/* Stage Latencies */}
              {Object.keys(data.stage_latencies_ms || {}).length > 0 && (
                <div className="rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-5">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--ink)] mb-3">
                    Pipeline Latency Distribution (ms)
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-[var(--mist)] text-[var(--steel)]">
                          <th className="pb-2 font-semibold">Stage / Subsystem</th>
                          <th className="pb-2 font-semibold">Invocations</th>
                          <th className="pb-2 font-semibold">Mean (ms)</th>
                          <th className="pb-2 font-semibold">p50 Median</th>
                          <th className="pb-2 font-semibold">p95 Tail</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--mist)]">
                        {Object.entries(data.stage_latencies_ms).map(([stage, lat]) => (
                          <tr key={stage} className="text-[var(--ink)]">
                            <td className="py-2.5 font-medium">{stage}</td>
                            <td className="py-2.5 text-[var(--steel)]">{lat.count}</td>
                            <td className="py-2.5 font-mono">{lat.mean_ms.toFixed(1)}</td>
                            <td className="py-2.5 font-mono">{lat.p50_ms.toFixed(1)}</td>
                            <td className="py-2.5 font-mono">{lat.p95_ms.toFixed(1)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-[var(--mist)] px-6 py-3 bg-[var(--surface-raised)] text-xs text-[var(--steel)]">
          <span>Scrapable Prometheus Metrics: <code>/metrics</code></span>
          <button
            onClick={onClose}
            className="rounded-xl bg-[var(--ink)] px-4 py-1.5 font-medium text-[var(--bg)] hover:opacity-90 transition"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
