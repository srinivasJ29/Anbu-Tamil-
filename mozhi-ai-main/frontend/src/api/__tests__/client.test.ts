import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { requestJson } from '../client';
import {
  EmptyContentError,
  RateLimitedError,
  ServerError,
} from '../errors';

describe('API Client Layer', () => {
  const originalFetch = globalThis.fetch;

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    globalThis.fetch = originalFetch;
  });

  it('successfully fetches and parses JSON response', async () => {
    const mockData = { languages: [{ code: 'ta', name: 'Tamil', native_name: 'தமிழ்' }] };
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => mockData,
    } as Response);

    const result = await requestJson('/languages');
    expect(result).toEqual(mockData);
    expect(globalThis.fetch).toHaveBeenCalledTimes(1);
  });

  it('throws RateLimitedError on HTTP 429', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 429,
      json: async () => ({ detail: 'Rate limit exceeded. Please wait.' }),
    } as Response);

    await expect(requestJson('/translate/text', { retryOnNetworkError: false })).rejects.toThrow(
      RateLimitedError
    );
  });

  it('throws EmptyContentError on HTTP 422', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 422,
      json: async () => ({ detail: 'Field required: text' }),
    } as Response);

    await expect(requestJson('/translate/text', { retryOnNetworkError: false })).rejects.toThrow(
      EmptyContentError
    );
  });

  it('throws ServerError on HTTP 500', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      json: async () => ({ detail: 'Internal model inference error' }),
    } as Response);

    await expect(requestJson('/translate/text', { retryOnNetworkError: false })).rejects.toThrow(
      ServerError
    );
  });

  it('retries once on transient network failure before failing', async () => {
    globalThis.fetch = vi
      .fn()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ status: 'recovered' }),
      } as Response);

    const result = await requestJson<{ status: string }>('/health', { retryOnNetworkError: true });
    expect(result).toEqual({ status: 'recovered' });
    expect(globalThis.fetch).toHaveBeenCalledTimes(2);
  });
});
