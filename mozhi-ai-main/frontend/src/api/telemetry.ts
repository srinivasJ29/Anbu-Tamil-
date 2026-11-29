/**
 * Mozhi AI - Real-time Telemetry & Prometheus Observability API Client
 * Endpoint: GET /tamilvision/telemetry
 */

import { requestJson } from './client';
import type { TelemetryData } from './types';

export const telemetryApi = {
  async getTelemetry(): Promise<TelemetryData> {
    return await requestJson<TelemetryData>('/tamilvision/telemetry', {
      method: 'GET',
      timeoutMs: 8000,
      retryOnNetworkError: false,
    });
  },
};
