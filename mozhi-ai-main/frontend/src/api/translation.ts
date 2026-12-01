/**
 * Mozhi AI - Translation & Multimodal API Client
 * Strictly preserves backend endpoints and payload contracts:
 * - GET /languages
 * - POST /translate/text
 * - POST /translate/image
 * - POST /translate/audio
 * - GET /tamilvision/tts
 */

import { getApiBaseUrl, requestBlob, requestJson } from './client';
import { EmptyContentError } from './errors';
import type { LanguageInfo, TranslationResponse, TranslationStyle } from './types';

const FALLBACK_LANGUAGES: LanguageInfo[] = [
  { code: 'ta', name: 'Tamil', native_name: 'தமிழ்', script: 'Tamil', rtl: false, providers: ['universal_free'], priority: 1 },
  { code: 'en', name: 'English', native_name: 'English', script: 'Latin', rtl: false, providers: ['universal_free'], priority: 2 },
  { code: 'hi', name: 'Hindi', native_name: 'हिन्दी', script: 'Devanagari', rtl: false, providers: ['universal_free'], priority: 3 },
  { code: 'te', name: 'Telugu', native_name: 'తెలుగు', script: 'Telugu', rtl: false, providers: ['universal_free'], priority: 4 },
  { code: 'ml', name: 'Malayalam', native_name: 'മലയാളം', script: 'Malayalam', rtl: false, providers: ['universal_free'], priority: 5 },
  { code: 'kn', name: 'Kannada', native_name: 'ಕನ್ನಡ', script: 'Kannada', rtl: false, providers: ['universal_free'], priority: 6 },
  { code: 'bn', name: 'Bengali', native_name: 'বাংলা', script: 'Bengali', rtl: false, providers: ['universal_free'], priority: 7 },
  { code: 'mr', name: 'Marathi', native_name: 'मराठी', script: 'Devanagari', rtl: false, providers: ['universal_free'], priority: 8 },
  { code: 'gu', name: 'Gujarati', native_name: 'ગુજરાતી', script: 'Gujarati', rtl: false, providers: ['universal_free'], priority: 9 },
  { code: 'pa', name: 'Punjabi', native_name: 'ਪੰਜਾਬੀ', script: 'Gurmukhi', rtl: false, providers: ['universal_free'], priority: 10 },
  { code: 'ur', name: 'Urdu', native_name: 'اردو', script: 'Arabic', rtl: true, providers: ['universal_free'], priority: 11 },
  { code: 'fr', name: 'French', native_name: 'Français', script: 'Latin', rtl: false, providers: ['universal_free'], priority: 12 },
  { code: 'de', name: 'German', native_name: 'Deutsch', script: 'Latin', rtl: false, providers: ['universal_free'], priority: 13 },
  { code: 'es', name: 'Spanish', native_name: 'Español', script: 'Latin', rtl: false, providers: ['universal_free'], priority: 14 },
  { code: 'ar', name: 'Arabic', native_name: 'العربية', script: 'Arabic', rtl: true, providers: ['universal_free'], priority: 15 },
  { code: 'ja', name: 'Japanese', native_name: '日本語', script: 'Japanese', rtl: false, providers: ['universal_free'], priority: 16 },
  { code: 'ko', name: 'Korean', native_name: '한국어', script: 'Hangul', rtl: false, providers: ['universal_free'], priority: 17 },
  { code: 'zh', name: 'Chinese', native_name: '中文', script: 'Han', rtl: false, providers: ['universal_free'], priority: 18 },
  { code: 'ru', name: 'Russian', native_name: 'Русский', script: 'Cyrillic', rtl: false, providers: ['universal_free'], priority: 19 },
  { code: 'kha', name: 'Khasi', native_name: 'Ka Ktien Khasi', script: 'Latin', rtl: false, providers: ['khasi_trained', 'gemini', 'groq'], priority: 20 },
];

function detectClientSourceLang(text: string): string {
  if (/[\u0B80-\u0BFF]/.test(text)) return 'ta';
  if (/[\u0900-\u097F]/.test(text)) return 'hi';
  if (/[\u0C00-\u0C7F]/.test(text)) return 'te';
  if (/[\u0D00-\u0D7F]/.test(text)) return 'ml';
  if (/[\u0C80-\u0CFF]/.test(text)) return 'kn';
  if (/[\u0980-\u09FF]/.test(text)) return 'bn';
  if (/[ïÏñÑ]/.test(text) || /\b(kumno|khublei|sngewbha|kaba|kiba|jong|hynrei|shnong|nga|phi|ngi|ngam|shano|balei|khynnah|mynta|hangne|hangno|kyrteng|kwah|pule|leit)\b/i.test(text)) {
    return 'kha';
  }
  return 'en';
}

const MYMEMORY_ERROR_MARKERS = [
  'QUERY LENGTH LIMIT',
  'PLEASE SELECT TWO DISTINCT',
  'IS AN INVALID',
  'MYMEMORY WARNING',
  'NO QUERY SPECIFIED',
];

async function directUniversalTranslate(
  text: string,
  sourceLang: string,
  targetLang: string,
  _style: TranslationStyle
): Promise<TranslationResponse> {
  const start = performance.now();
  const sl = sourceLang === 'auto' ? detectClientSourceLang(text) : sourceLang.toLowerCase();
  const tl = targetLang.toLowerCase();

  if (sl === tl) {
    return {
      request_id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
      status: 'completed',
      detected_language: sl,
      target_language: targetLang,
      original_content: text,
      translated_content: text,
      processing_duration_ms: Math.round(performance.now() - start),
      provider: 'passthrough',
      metadata: { is_mixed: false, is_tanglish: false },
    };
  }

  if (sl === 'kha' || tl === 'kha') {
    throw new Error('Khasi translation requires the backend service. Please ensure the backend server is running.');
  }

  try {
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(text.slice(0, 280))}&langpair=${encodeURIComponent(`${sl}|${tl}`)}`;
    const res = await fetch(url);
    if (res.ok) {
      const data = await res.json();
      if (data?.responseStatus && data.responseStatus !== 200) {
        throw new Error(data?.responseDetails || 'Translation provider returned an error.');
      }
      let translated = data?.responseData?.translatedText?.trim() || '';
      const isErr = (s: string) =>
        MYMEMORY_ERROR_MARKERS.some((marker) => s.toUpperCase().includes(marker));
      if (!translated || translated === text || isErr(translated)) {
        translated = '';
        if (Array.isArray(data?.matches)) {
          for (const m of data.matches) {
            const cand = (m.translation || '').trim();
            if (cand && cand !== text && !isErr(cand)) {
              translated = cand;
              break;
            }
          }
        }
      }

      if (translated && !isErr(translated)) {
        return {
          request_id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
          status: 'completed',
          detected_language: sl,
          target_language: targetLang,
          original_content: text,
          translated_content: translated,
          processing_duration_ms: Math.round(performance.now() - start),
          provider: 'universal_free',
          metadata: { is_mixed: false, is_tanglish: false },
        };
      }
    }
  } catch (err) {
    console.error('Direct translation fallback failed:', err);
  }

  return {
    request_id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
    status: 'completed',
    detected_language: sl,
    target_language: targetLang,
    original_content: text,
    translated_content: text,
    processing_duration_ms: Math.round(performance.now() - start),
    provider: 'fallback',
    metadata: { is_mixed: false, is_tanglish: false },
  };
}

export const translationApi = {
  /**
   * Fetches supported language inventory.
   */
  async getLanguages(): Promise<LanguageInfo[]> {
    try {
      const data = await requestJson<{ languages: LanguageInfo[] }>('/languages', {
        method: 'GET',
        timeoutMs: 8000,
      });
      if (data && Array.isArray(data.languages) && data.languages.length > 0) {
        return data.languages;
      }
    } catch {
      // Fallback if backend is not running or on standalone mobile
    }
    return FALLBACK_LANGUAGES;
  },

  /**
   * Translates text across natural, literal, professional, casual, academic, and simplified styles.
   */
  async translateText(params: {
    text: string;
    source_language: string;
    target_language: string;
    style: TranslationStyle;
    signal?: AbortSignal;
  }): Promise<TranslationResponse> {
    const trimmed = params.text.trim();
    if (!trimmed) {
      throw new EmptyContentError('Please enter text to translate.');
    }

    try {
      return await requestJson<TranslationResponse>('/translate/text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: trimmed,
          source_language: params.source_language,
          target_language: params.target_language,
          style: params.style,
          save_history: false,
        }),
        signal: params.signal,
        timeoutMs: 25000,
      });
    } catch (err: any) {
      if (err?.name === 'AbortError' || err instanceof EmptyContentError) {
        throw err;
      }
      console.warn('Backend translation failed, falling back to universal translator:', err);
      return await directUniversalTranslate(
        trimmed,
        params.source_language,
        params.target_language,
        params.style
      );
    }
  },

  /**
   * Translates text extracted from an uploaded document, sign, or camera photo.
   */
  async translateImage(params: {
    file: File;
    source_language: string;
    target_language: string;
    style: TranslationStyle;
  }): Promise<TranslationResponse> {
    if (!params.file) {
      throw new EmptyContentError('Please select or upload an image file.');
    }

    const form = new FormData();
    form.append('file', params.file);
    form.append('source_language', params.source_language);
    form.append('target_language', params.target_language);
    form.append('style', params.style);
    form.append('save_history', 'false');

    return await requestJson<TranslationResponse>('/translate/image', {
      method: 'POST',
      body: form,
      timeoutMs: 45000,
    });
  },

  /**
   * Translates spoken audio from voice recording or uploaded sound file.
   */
  async translateAudio(params: {
    file: File;
    source_language: string;
    target_language: string;
    style: TranslationStyle;
  }): Promise<TranslationResponse> {
    if (!params.file) {
      throw new EmptyContentError('Please provide an audio recording or file.');
    }

    const form = new FormData();
    form.append('file', params.file);
    form.append('source_language', params.source_language);
    form.append('target_language', params.target_language);
    form.append('style', params.style);
    form.append('save_history', 'false');

    return await requestJson<TranslationResponse>('/translate/audio', {
      method: 'POST',
      body: form,
      timeoutMs: 45000,
    });
  },

  /**
   * Returns audio stream URL for bilingual TTS.
   */
  getTTSAudioUrl(text: string, lang = 'ta'): string {
    const encoded = encodeURIComponent(text.trim());
    return `${getApiBaseUrl()}/tamilvision/tts?text=${encoded}&lang=${encodeURIComponent(lang)}`;
  },

  /**
   * Synthesizes speech to an MP3 Blob.
   */
  async synthesizeSpeech(text: string, lang = 'ta'): Promise<Blob> {
    const encoded = encodeURIComponent(text.trim());
    return await requestBlob(`/tamilvision/tts?text=${encoded}&lang=${encodeURIComponent(lang)}`, {
      method: 'GET',
      timeoutMs: 20000,
    });
  },
};

