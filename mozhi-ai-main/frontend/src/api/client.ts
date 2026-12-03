/**
 * Mozhi AI - Core API Client
 * Robust fetch wrapper with AbortController timeout, single automatic retry,
 * and strongly-typed error transformation.
 */

import {
  AppError,
  EmptyContentError,
  RateLimitedError,
  ServerError,
  TimeoutError,
  toAppError,
} from './errors';

import { isCapacitorNative } from './mobileEngine';

const DEFAULT_TIMEOUT_MS = 25000;
export const BACKEND_URL_STORAGE_KEY = 'anbu-tamil-backend-url';

export function getConfiguredBackendUrl(): string {
  try {
    return (window.localStorage?.getItem(BACKEND_URL_STORAGE_KEY) || '').trim();
  } catch {
    return '';
  }
}

export function setConfiguredBackendUrl(rawUrl: string): string {
  const cleaned = (rawUrl || '').trim().replace(/\/+$/, '');
  const normalized = cleaned
    ? cleaned.endsWith('/api/v1')
      ? cleaned
      : `${cleaned}/api/v1`
    : '';
  try {
    if (normalized) {
      window.localStorage?.setItem(BACKEND_URL_STORAGE_KEY, normalized);
    } else {
      window.localStorage?.removeItem(BACKEND_URL_STORAGE_KEY);
    }
  } catch {
    // Ignore storage unavailability
  }
  return normalized;
}

export function shouldUseStandaloneMobile(): boolean {
  if (!isCapacitorNative()) return false;
  const custom = getConfiguredBackendUrl();
  const envUrl = (import.meta.env.VITE_API_BASE_URL || '').trim();
  return !custom && !envUrl;
}

export function getApiBaseUrl(): string {
  const custom = getConfiguredBackendUrl();
  if (custom) {
    return custom.replace(/\/+$/, '');
  }
  const envUrl = import.meta.env.VITE_API_BASE_URL;
  if (envUrl && typeof envUrl === 'string' && envUrl.trim().length > 0) {
    return envUrl.trim().replace(/\/+$/, '');
  }
  // Default to relative /api/v1 or local backend port
  return 'http://127.0.0.1:8000/api/v1';
}

interface RequestOptions extends RequestInit {
  timeoutMs?: number;
  retryOnNetworkError?: boolean;
}

export async function requestJson<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const {
    timeoutMs = DEFAULT_TIMEOUT_MS,
    retryOnNetworkError = true,
    ...fetchInit
  } = options;

  const url = `${getApiBaseUrl()}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  let attemptsLeft = retryOnNetworkError ? 2 : 1;
  let lastError: unknown = null;

  while (attemptsLeft > 0) {
    attemptsLeft--;
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    // If caller provided their own signal, tie them together
    let combinedSignal = controller.signal;
    if (fetchInit.signal) {
      fetchInit.signal.addEventListener('abort', () => controller.abort());
    }

    try {
      const response = await fetch(url, {
        ...fetchInit,
        signal: combinedSignal,
      });
      clearTimeout(timeoutId);

      if (!response.ok) {
        let detail = `Request failed with HTTP status ${response.status}`;
        try {
          const errorPayload = await response.json();
          detail = errorPayload.detail || errorPayload.message || detail;
        } catch {
          // Non-JSON error body
        }

        if (response.status === 429) {
          throw new RateLimitedError(detail);
        }
        if (response.status === 422 || response.status === 400) {
          throw new EmptyContentError(detail);
        }
        throw new ServerError(response.status, detail);
      }

      const data = (await response.json()) as T;
      return data;
    } catch (err: unknown) {
      clearTimeout(timeoutId);

      if (err instanceof DOMException && err.name === 'AbortError') {
        if (fetchInit.signal?.aborted) {
          throw err;
        }
        throw new TimeoutError(timeoutMs);
      }

      if (err instanceof AppError && !err.retryable) {
        throw err;
      }

      lastError = err;
      if (attemptsLeft > 0) {
        // Wait 400ms before retrying once on transient network failure
        await new Promise((resolve) => setTimeout(resolve, 400));
        continue;
      }
    }
  }

  throw toAppError(lastError);
}

export async function requestBlob(
  endpoint: string,
  options: RequestOptions = {}
): Promise<Blob> {
  const {
    timeoutMs = DEFAULT_TIMEOUT_MS,
    retryOnNetworkError = true,
    ...fetchInit
  } = options;

  const url = `${getApiBaseUrl()}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...fetchInit,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new ServerError(response.status, `Failed to fetch audio stream (${response.status})`);
    }

    return await response.blob();
  } catch (err) {
    clearTimeout(timeoutId);
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new TimeoutError(timeoutMs);
    }
    throw toAppError(err);
  }
}

