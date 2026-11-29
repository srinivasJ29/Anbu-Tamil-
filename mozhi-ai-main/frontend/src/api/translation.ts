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

export const translationApi = {
  /**
   * Fetches supported language inventory.
   */
  async getLanguages(): Promise<LanguageInfo[]> {
    const data = await requestJson<{ languages: LanguageInfo[] }>('/languages', {
      method: 'GET',
      timeoutMs: 10000,
    });
    return data.languages;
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

