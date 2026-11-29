import { useEffect, useState } from 'react';
import { Activity, X, RefreshCw, Cpu, Zap, Database, Server, ExternalLink } from 'lucide-react';

interface TelemetryData {
  status: string;
  uptime_seconds: number;
  total_requests: number;
  requests_by_endpoint: Record<string, number>;
  stage_latencies_ms: Record<string, { count: number; mean_ms: number; p50_ms: number; p95_ms: number }>;
  cache_efficiency: Record<string, { hits: number; misses: number; hit_ratio_percent: number }>;
  system_telemetry: {
    cpu_percent: number;
    memory_percent: number;
    memory_used_mb: number;
    memory_total_mb: number;
    disk_c_free_gb: number;
    disk_d_free_gb: number | null;
  };
}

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
      const res = await fetch('/api/v1/tamilvision/telemetry');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      setData(json);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch telemetry');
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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="relative flex max-h-[90vh] w-full max-w-4xl flex-col rounded-3xl border border-[var(--border)] bg-[var(--surface)] shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[var(--border)] px-6 py-4 bg-[var(--bg)]/50">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-500">
              <Activity className="h-5 w-5 animate-pulse" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-bold text-[var(--text)]">System Observability & Telemetry</h2>
                <span className="flex items-center gap-1 rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-bold text-emerald-600 dark:text-emerald-400">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-ping" />
                  Live Metrics
                </span>
              </div>
              <p className="text-xs text-[var(--text-secondary)]">
                Real-time latency breakdown, cache hit ratios, and Prometheus telemetry
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={fetchTelemetry}
              disabled={loading}
              className="rounded-xl border border-[var(--border)] p-2 text-[var(--text-secondary)] hover:text-[var(--text)] hover:bg-[var(--bg)] transition disabled:opacity-50"
              title="Refresh Telemetry"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
            <button
              onClick={onClose}
              className="rounded-xl border border-[var(--border)] p-2 text-[var(--text-secondary)] hover:text-[var(--text)] hover:bg-[var(--bg)] transition"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {error && (
            <div className="rounded-2xl border border-rose-500/20 bg-rose-500/10 p-4 text-xs text-rose-500">
              Telemetry unavailable: {error}
            </div>
          )}

          {data && (
            <>
              {/* Top Stats Overview */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/60 p-3.5">
                  <div className="text-[11px] font-medium text-[var(--text-secondary)]">Uptime</div>
                  <div className="mt-1 text-lg font-bold text-[var(--text)]">
                    {formatUptime(data.uptime_seconds)}
                  </div>
                </div>

                <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/60 p-3.5">
                  <div className="text-[11px] font-medium text-[var(--text-secondary)]">Total Requests</div>
                  <div className="mt-1 text-lg font-bold text-[var(--text)]">
                    {data.total_requests.toLocaleString()}
                  </div>
                </div>

                <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/60 p-3.5">
                  <div className="text-[11px] font-medium text-[var(--text-secondary)]">CPU Utilization</div>
                  <div className="mt-1 text-lg font-bold text-emerald-600 dark:text-emerald-400">
                    {data.system_telemetry.cpu_percent}%
                  </div>
                </div>

                <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/60 p-3.5">
                  <div className="text-[11px] font-medium text-[var(--text-secondary)]">Drive D Storage</div>
                  <div className="mt-1 text-lg font-bold text-amber-600 dark:text-amber-400">
                    {data.system_telemetry.disk_d_free_gb ?? 'N/A'} GB free
                  </div>
                </div>
              </div>

              {/* Host Resource Meters */}
              <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/40 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                  <Cpu className="h-4 w-4 text-[var(--primary)]" />
                  Host Resource Capacity
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {/* Memory */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-[var(--text-secondary)]">RAM Usage</span>
                      <span className="text-[var(--text)]">
                        {data.system_telemetry.memory_used_mb} / {data.system_telemetry.memory_total_mb} MB ({data.system_telemetry.memory_percent}%)
                      </span>
                    </div>
                    <div className="h-2 w-full rounded-full bg-[var(--border)] overflow-hidden">
                      <div
                        className="h-full bg-[var(--primary)] transition-all duration-500"
                        style={{ width: `${Math.min(data.system_telemetry.memory_percent, 100)}%` }}
                      />
                    </div>
                  </div>

                  {/* Disk C */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-[var(--text-secondary)]">Drive C Free Space</span>
                      <span className="text-[var(--text)]">{data.system_telemetry.disk_c_free_gb} GB</span>
                    </div>
                    <div className="h-2 w-full rounded-full bg-[var(--border)] overflow-hidden">
                      <div className="h-full bg-emerald-500 transition-all duration-500" style={{ width: '100%' }} />
                    </div>
                  </div>
                </div>
              </div>

              {/* Pipeline Stage Latencies */}
              <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/40 p-4 space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                  <Zap className="h-4 w-4 text-amber-500" />
                  Pipeline Latency Distributions
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[var(--border)] text-[var(--text-secondary)]">
                        <th className="pb-2 font-semibold">Stage Name</th>
                        <th className="pb-2 font-semibold">Count</th>
                        <th className="pb-2 font-semibold">Mean (ms)</th>
                        <th className="pb-2 font-semibold">p50 (ms)</th>
                        <th className="pb-2 font-semibold">p95 (ms)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border)]/50">
                      {Object.keys(data.stage_latencies_ms).length === 0 ? (
                        <tr>
                          <td colSpan={5} className="py-3 text-center text-[var(--text-secondary)]">
                            No requests executed yet.
                          </td>
                        </tr>
                      ) : (
                        Object.entries(data.stage_latencies_ms).map(([stage, stats]) => (
                          <tr key={stage} className="hover:bg-[var(--surface)]/50">
                            <td className="py-2.5 font-mono text-[var(--text)]">{stage}</td>
                            <td className="py-2.5 text-[var(--text-secondary)]">{stats.count}</td>
                            <td className="py-2.5 font-semibold text-emerald-600 dark:text-emerald-400">{stats.mean_ms} ms</td>
                            <td className="py-2.5 text-[var(--text-secondary)]">{stats.p50_ms} ms</td>
                            <td className="py-2.5 text-[var(--text-secondary)]">{stats.p95_ms} ms</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Cache Efficiency & Prometheus Endpoint */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* Cache Stats */}
                <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/40 p-4 space-y-2">
                  <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                    <Database className="h-4 w-4 text-purple-500" />
                    Cache Efficiency
                  </div>
                  {Object.keys(data.cache_efficiency).length === 0 ? (
                    <p className="text-xs text-[var(--text-secondary)]">No cache events logged yet.</p>
                  ) : (
                    Object.entries(data.cache_efficiency).map(([name, s]) => (
                      <div key={name} className="flex items-center justify-between text-xs py-1">
                        <span className="font-mono text-[var(--text)]">{name}</span>
                        <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                          {s.hit_ratio_percent}% hit ({s.hits} hits / {s.misses} misses)
                        </span>
                      </div>
                    ))
                  )}
                </div>

                {/* Prometheus Export */}
                <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/40 p-4 space-y-2 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                      <Server className="h-4 w-4 text-cyan-500" />
                      Prometheus Metrics Scraper
                    </div>
                    <p className="text-xs text-[var(--text-secondary)] mt-1">
                      Standard text/plain exposition format compatible with Grafana & Prometheus server scraping.
                    </p>
                  </div>
                  <a
                    href="http://127.0.0.1:8000/metrics"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--primary)] hover:underline pt-2"
                  >
                    <span>View /metrics Endpoint</span>
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
