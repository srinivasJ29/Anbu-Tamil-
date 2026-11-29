/**
 * Mozhi AI - API Types & Contract Definitions
 * Strict frontend contract mapping directly to backend REST endpoints.
 */

export type InputMode = 'text' | 'image' | 'audio' | 'live';

export type TranslationStyle =
  | 'Natural'
  | 'Literal'
  | 'Professional'
  | 'Casual'
  | 'Academic'
  | 'Simplified';

export interface LanguageInfo {
  code: string;
  name: string;
  native_name: string;
  script: string;
  rtl: boolean;
  providers: string[];
  priority: number;
}

export interface TimestampedSegment {
  start: number;
  end: number;
  original_text: string;
  translated_text: string;
  speaker?: string | null;
  uncertain?: boolean;
}

export interface TranslationResponse {
  request_id: string;
  status: string;
  detected_language: string;
  target_language: string;
  original_content: string;
  translated_content: string;
  segments?: TimestampedSegment[] | null;
  processing_duration_ms: number;
  warnings?: string[];
  provider?: string;
  metadata?: Record<string, any> | null;
}

export interface TelemetryData {
  status: string;
  uptime_seconds: number;
  total_requests: number;
  requests_by_endpoint: Record<string, number>;
  stage_latencies_ms: Record<
    string,
    {
      count: number;
      mean_ms: number;
      p50_ms: number;
      p95_ms: number;
    }
  >;
  system_telemetry: {
    cpu_percent: number;
    memory_percent: number;
    memory_used_mb: number;
    memory_total_mb: number;
    disk_c_free_gb: number;
    disk_d_free_gb: number;
  };
}
