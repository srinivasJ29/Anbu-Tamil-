import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import {
  detectMobileLanguage,
  normalizeTanglishToTamil,
  translateStandaloneMobile,
} from '../mobileEngine';

describe('Mobile Standalone Engine', () => {
  const origFetch = globalThis.fetch;

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    globalThis.fetch = origFetch;
  });

  it('detects Tamil, Tanglish, Khasi, and English accurately', () => {
    expect(detectMobileLanguage('வணக்கம்').lang).toBe('ta');
    expect(detectMobileLanguage('Naan nalaiku college poganum.')).toEqual({
      lang: 'ta',
      isTanglish: true,
    });
    expect(detectMobileLanguage('Phi leit shano?').lang).toBe('kha');
    expect(detectMobileLanguage('Nga kwah ban bam ja.').lang).toBe('kha');
    expect(detectMobileLanguage('Where are you going?').lang).toBe('en');
  });

  it('normalizes Tanglish tokens to Tamil script while preserving English loanwords', () => {
    const out = normalizeTanglishToTamil('Naan nalaiku college poganum.');
    expect(out).toContain('நான்');
    expect(out).toContain('நாளைக்கு');
    expect(out).toContain('college');
    expect(out).toContain('போகணும்');
  });

  it('translates Khasi <-> English cleanly offline without errors', async () => {
    globalThis.fetch = vi.fn().mockRejectedValue(new Error('offline'));

    const res1 = await translateStandaloneMobile('Phi leit shano?', 'auto', 'en', 'Natural');
    expect(res1.detected_language).toBe('kha');
    expect(res1.translated_content).toBe('Where are you going?');

    const res2 = await translateStandaloneMobile('Where are you going?', 'en', 'kha', 'Natural');
    expect(res2.translated_content).toBe('Shano phi leit?');
  });
});
