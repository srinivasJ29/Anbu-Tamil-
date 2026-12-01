import React, { useEffect, useRef, useState } from 'react';
import {
  ClipboardPaste,
  X,
  Languages,
  AlertCircle,
  RotateCcw,
  CornerDownLeft,
  Sparkles,
} from 'lucide-react';
import { translationApi } from '../../api/translation';
import { useAppStore } from '../../stores/useAppStore';
import type { TranslationStyle } from '../../types/translation';
import { OutputActions } from '../../components/OutputActions';
import { LanguageTransformationEngine } from '../../components/LanguageTransformationEngine';

const STYLES: TranslationStyle[] = [
  'Natural',
  'Literal',
  'Professional',
  'Casual',
  'Academic',
  'Simplified',
];

export function TextWorkspace() {
  const {
    sourceLanguage,
    targetLanguage,
    style,
    setStyle,
    setDetectedLanguage,
  } = useAppStore();

  const [inputText, setInputText] = useState('');
  const [outputText, setOutputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [durationMs, setDurationMs] = useState<number | null>(null);
  const [copied, setCopied] = useState(false);
  const [showTransformation, setShowTransformation] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const handleCopy = async () => {
    if (!outputText) return;
    try {
      await navigator.clipboard.writeText(outputText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard write fallback
    }
  };

  const handleClearOutput = () => {
    setOutputText('');
    setError(null);
    setDurationMs(null);
  };

  const runTranslation = async (textToTranslate: string) => {
    const sanitized = textToTranslate.replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');
    const trimmed = sanitized.trim();

    if (!trimmed) {
      setOutputText('');
      setError(null);
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);

    try {
      const res = await translationApi.translateText({
        text: trimmed,
        source_language: sourceLanguage,
        target_language: targetLanguage,
        style,
        signal: controller.signal,
      });

      setOutputText(res.translated_content);
      if (res.detected_language) {
        setDetectedLanguage(res.detected_language);
      }
      setDurationMs(res.processing_duration_ms || null);
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        setError(err.message || 'Translation failed. Please check network connection and try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      runTranslation(inputText);
    }
  };

  useEffect(() => {
    if (!inputText.trim()) {
      setOutputText('');
      setDetectedLanguage(null);
      return;
    }
    const timer = setTimeout(() => {
      runTranslation(inputText);
    }, 1200);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inputText, sourceLanguage, targetLanguage, style]);

  const handlePaste = async () => {
    try {
      const clip = await navigator.clipboard.readText();
      if (clip) {
        const sanitized = clip.replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');
        setInputText(sanitized);
      }
    } catch {
      // Ignore
    }
  };

  const handleClear = () => {
    abortRef.current?.abort();
    setInputText('');
    setOutputText('');
    setDetectedLanguage(null);
    setError(null);
    setDurationMs(null);
  };

  const wordCount = inputText.trim() ? inputText.trim().split(/\s+/).length : 0;

  return (
    <div className="space-y-4">
      {/* Style Selector & Actions Row */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--mist)] pb-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)] mr-1">
            Style:
          </span>
          {STYLES.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setStyle(s)}
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-all cursor-pointer ${
                style === s
                  ? 'bg-gradient-to-r from-amber-500 to-orange-600 text-white shadow-sm shadow-orange-500/30 scale-[1.02]'
                  : 'border border-[var(--mist)] bg-transparent text-[var(--steel)] hover:text-amber-600 hover:border-amber-400'
              }`}
            >
              {s}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          {/* 3D Particle Transformation Engine Toggle */}
          <button
            type="button"
            onClick={() => setShowTransformation((prev) => !prev)}
            className={`flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-bold transition-all cursor-pointer ${
              showTransformation
                ? 'border-violet-400 bg-violet-500/20 text-violet-300 shadow-[0_0_15px_rgba(139,92,246,0.3)]'
                : 'border-[var(--mist)] text-[var(--steel)] hover:text-violet-400 hover:border-violet-400/50'
            }`}
          >
            <Sparkles className="h-3.5 w-3.5 text-violet-400 animate-pulse" />
            <span>{showTransformation ? 'Hide 3D Transit' : '3D Particle Transformation'}</span>
          </button>

          <span className="hidden text-[11px] text-[var(--steel)] sm:inline-flex items-center gap-1 font-mono">
            <kbd className="rounded border border-[var(--mist)] px-1.5 py-0.5 text-[10px]">⌘/Ctrl+Enter</kbd>
          </span>

          <button
            type="button"
            onClick={() => runTranslation(inputText)}
            disabled={loading || !inputText.trim()}
            className="btn-primary flex items-center gap-2 py-2 text-xs cursor-pointer"
          >
            {loading ? (
              <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
            ) : (
              <CornerDownLeft className="h-3.5 w-3.5" />
            )}
            <span>Translate</span>
          </button>
        </div>
      </div>

      {/* Optional Embedded 3D Language Transformation Engine */}
      {showTransformation && (
        <div className="my-2 transition-all">
          <LanguageTransformationEngine
            customSource={inputText.trim() ? inputText.trim().split(/[\n.]/)[0] : undefined}
            customTarget={outputText.trim() ? outputText.trim().split(/[\n.]/)[0] : undefined}
          />
        </div>
      )}

      {/* Dual Panel Workspace (Side by Side Desktop / Stacked Mobile) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Left Panel: INPUT TEXT */}
        <div className="flex min-h-[360px] flex-col rounded-3xl border border-neutral-200/80 dark:border-white/10 bg-white/95 dark:bg-[#0c102b]/80 p-5 shadow-xl backdrop-blur-2xl transition-shadow hover:shadow-2xl">
          {/* Panel Header */}
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
              INPUT TEXT
            </h2>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={handlePaste}
                title="Paste from clipboard"
                className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)] cursor-pointer"
              >
                <ClipboardPaste className="h-3.5 w-3.5" />
                <span>Paste</span>
              </button>
              {inputText && (
                <button
                  type="button"
                  onClick={handleClear}
                  title="Clear text"
                  className="rounded-lg p-1 text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)] cursor-pointer"
                  aria-label="Clear input text"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>

          {/* Text Area */}
          <textarea
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type or paste text in Tamil, Tanglish, English, Telugu, Hindi, or any supported language..."
            rows={8}
            className="tamil-text w-full flex-1 resize-none bg-transparent text-base leading-relaxed text-neutral-900 dark:text-neutral-100 outline-none placeholder:text-neutral-400 dark:placeholder:text-neutral-500 font-medium"
            aria-label="Source text to translate"
          />

          {/* Panel Footer */}
          <div className="mt-4 flex flex-wrap items-center justify-between border-t border-[var(--mist)] pt-3 text-xs text-[var(--steel)]">
            <span className="font-mono">
              {inputText.length} chars · {wordCount} words
            </span>
            <span className="flex items-center gap-1 text-[11px] font-medium tracking-wide">
              <Languages className="h-3.5 w-3.5" /> Supports Tamil script &amp; Tanglish
            </span>
          </div>
        </div>

        {/* Right Panel: TRANSLATION */}
        <div className="flex min-h-[360px] flex-col rounded-3xl border border-neutral-200/80 dark:border-white/10 bg-white/95 dark:bg-[#0c102b]/80 p-5 shadow-xl backdrop-blur-2xl transition-shadow hover:shadow-2xl">
          {/* Panel Header */}
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                TRANSLATION
              </h2>
              <div
                className={`flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-bold ${
                  loading
                    ? 'border-amber-400 bg-amber-500/10 text-amber-600 dark:text-amber-400'
                    : outputText
                    ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                    : 'border-[var(--mist)] bg-[var(--surface-raised)] text-[var(--steel)]'
                }`}
              >
                <span
                  className={`inline-block h-1.5 w-1.5 rounded-full ${
                    loading
                      ? 'bg-amber-500 animate-ping'
                      : outputText
                      ? 'bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.8)]'
                      : 'bg-[var(--steel)]'
                  }`}
                />
                <span>{loading ? 'Translating...' : outputText ? 'Complete' : 'Ready'}</span>
              </div>
            </div>

            <div className="flex items-center gap-1.5">
              {durationMs !== null && !loading && outputText && (
                <span className="font-mono text-[11px] text-[var(--steel)] mr-1">
                  {durationMs} ms
                </span>
              )}
              {outputText && (
                <>
                  <button
                    type="button"
                    onClick={handleCopy}
                    className="rounded-lg px-2 py-1 text-xs font-medium text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)] transition-colors cursor-pointer"
                  >
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  <button
                    type="button"
                    onClick={handleClearOutput}
                    className="rounded-lg px-2 py-1 text-xs font-medium text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)] transition-colors cursor-pointer"
                  >
                    Clear
                  </button>
                </>
              )}
            </div>
          </div>

          {/* Output Content */}
          <div className="flex-1">
            {loading ? (
              <div className="space-y-3 pt-2">
                <div className="skeleton-shimmer h-4 w-5/6 rounded-md" />
                <div className="skeleton-shimmer h-4 w-full rounded-md" />
                <div className="skeleton-shimmer h-4 w-4/6 rounded-md" />
                <div className="skeleton-shimmer h-4 w-3/4 rounded-md" />
              </div>
            ) : error ? (
              <div className="flex flex-col gap-2.5 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-rose-300">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
                  <span className="text-xs font-bold uppercase tracking-wider">Translation Notice</span>
                </div>
                <p className="text-sm leading-relaxed text-neutral-300">{error}</p>
                <div className="pt-1">
                  <button
                    type="button"
                    onClick={() => runTranslation(inputText)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-rose-400/50 px-2.5 py-1 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 cursor-pointer"
                  >
                    <RotateCcw className="h-3 w-3" />
                    <span>Retry</span>
                  </button>
                </div>
              </div>
            ) : outputText ? (
              <div className="tamil-text whitespace-pre-wrap text-base leading-relaxed text-neutral-900 dark:text-neutral-100 font-medium">
                {outputText}
              </div>
            ) : (
              <div className="flex h-full min-h-[160px] items-center justify-center text-center">
                <p className="text-sm font-medium text-[var(--steel)]/60">
                  Your translation appears here.
                </p>
              </div>
            )}
          </div>

          {/* Footer Actions */}
          <OutputActions
            text={outputText}
            language={targetLanguage}
            onRegenerate={() => runTranslation(inputText)}
          />
        </div>
      </div>
    </div>
  );
}
