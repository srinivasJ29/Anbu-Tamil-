import React, { useEffect, useRef, useState } from 'react';
import {
  ClipboardPaste,
  X,
  Languages,
  AlertCircle,
  RotateCcw,
  CornerDownLeft,
} from 'lucide-react';
import { translationApi } from '../../api/translation';
import { useAppStore } from '../../stores/useAppStore';
import type { TranslationStyle } from '../../types/translation';
import { OutputActions } from '../../components/OutputActions';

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
    // Sanitize input (strip hidden control characters except newlines/tabs)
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

  // Keyboard shortcut: Ctrl+Enter or Cmd+Enter to translate immediately
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      runTranslation(inputText);
    }
  };

  // Debounced translation on typing (1.2s delay for natural typing rhythm)
  useEffect(() => {
    if (!inputText.trim()) {
      setOutputText('');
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
      // Permission denied or clipboard empty
    }
  };

  const handleClear = () => {
    setInputText('');
    setOutputText('');
    setError(null);
    setDurationMs(null);
  };

  const wordCount = inputText.trim() ? inputText.trim().split(/\s+/).length : 0;

  return (
    <div className="space-y-4">
      {/* Style Selector & Translate Trigger Row */}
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
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-all ${
                style === s
                  ? 'bg-[var(--ink)] text-[var(--bg)] shadow-xs scale-[1.02]'
                  : 'border border-[var(--mist)] bg-transparent text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)]'
              }`}
            >
              {s}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <span className="hidden text-[11px] text-[var(--steel)] sm:inline-flex items-center gap-1 font-mono">
            <kbd className="rounded border border-[var(--mist)] px-1.5 py-0.5 text-[10px]">⌘/Ctrl+Enter</kbd>
          </span>
          <button
            type="button"
            onClick={() => runTranslation(inputText)}
            disabled={loading || !inputText.trim()}
            className="btn-primary flex items-center gap-2 py-2 text-xs"
          >
            {loading ? (
              <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent dark:border-black dark:border-t-transparent" />
            ) : (
              <CornerDownLeft className="h-3.5 w-3.5" />
            )}
            <span>Translate</span>
          </button>
        </div>
      </div>

      {/* Dual Panel Workspace (Side by Side Desktop / Stacked Mobile) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Left Panel: INPUT TEXT */}
        <div className="flex min-h-[360px] flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5 transition-shadow hover:shadow-sm">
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
                className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)]"
              >
                <ClipboardPaste className="h-3.5 w-3.5" />
                <span>Paste</span>
              </button>
              {inputText && (
                <button
                  type="button"
                  onClick={handleClear}
                  title="Clear text"
                  className="rounded-lg p-1 text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)]"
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
            placeholder="Type or paste text in Tamil, Tanglish, English, or any supported language..."
            rows={8}
            className="tamil-text w-full flex-1 resize-none bg-transparent text-base leading-relaxed text-[var(--ink)] outline-none placeholder:text-[var(--steel)]/40"
            aria-label="Source text to translate"
          />

          {/* Panel Footer: Counts & Tamil Script Hint */}
          <div className="mt-4 flex flex-wrap items-center justify-between border-t border-[var(--mist)] pt-3 text-xs text-[var(--steel)]">
            <span className="font-mono">
              {inputText.length} chars · {wordCount} words
            </span>
            <span className="flex items-center gap-1 text-[11px] font-medium tracking-wide">
              <Languages className="h-3.5 w-3.5" /> Supports Tamil script & Tanglish
            </span>
          </div>
        </div>

        {/* Right Panel: TRANSLATION */}
        <div className="flex min-h-[360px] flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5 transition-shadow hover:shadow-sm">
          {/* Panel Header with Ready Status */}
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                TRANSLATION
              </h2>
              {/* Ready status badge */}
              <div className="flex items-center gap-1.5 rounded-full border border-[var(--mist)] bg-[var(--surface-raised)] px-2 py-0.5 text-[10px] font-semibold text-[var(--steel)]">
                <span
                  className={`inline-block h-1.5 w-1.5 rounded-full ${
                    loading
                      ? 'bg-[var(--ink)] animate-ping'
                      : outputText
                      ? 'bg-[var(--ink)]'
                      : 'bg-[var(--steel)]'
                  }`}
                />
                <span>{loading ? 'Translating' : outputText ? 'Complete' : 'Ready'}</span>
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
                    className="rounded-lg px-2 py-1 text-xs font-medium text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)] transition-colors"
                  >
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  <button
                    type="button"
                    onClick={handleClearOutput}
                    className="rounded-lg px-2 py-1 text-xs font-medium text-[var(--steel)] hover:bg-[var(--surface-raised)] hover:text-[var(--ink)] transition-colors"
                  >
                    Clear
                  </button>
                </>
              )}
            </div>
          </div>

          {/* Output Content / Loading Shimmer / Monochrome Error */}
          <div className="flex-1">
            {loading ? (
              <div className="space-y-3 pt-2">
                <div className="skeleton-shimmer h-4 w-5/6 rounded-md" />
                <div className="skeleton-shimmer h-4 w-full rounded-md" />
                <div className="skeleton-shimmer h-4 w-4/6 rounded-md" />
                <div className="skeleton-shimmer h-4 w-3/4 rounded-md" />
              </div>
            ) : error ? (
              <div className="monochrome-error-box flex flex-col gap-2.5">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0 text-[var(--ink)]" />
                  <span className="text-xs font-bold uppercase tracking-wider">Translation Notice</span>
                </div>
                <p className="text-sm leading-relaxed text-[var(--steel)]">{error}</p>
                <div className="pt-1">
                  <button
                    type="button"
                    onClick={() => runTranslation(inputText)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ink)] px-2.5 py-1 text-xs font-semibold text-[var(--ink)] hover:bg-[var(--surface-raised)]"
                  >
                    <RotateCcw className="h-3 w-3" />
                    <span>Retry</span>
                  </button>
                </div>
              </div>
            ) : outputText ? (
              <div className="tamil-text whitespace-pre-wrap text-base leading-relaxed text-[var(--ink)]">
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

          {/* Footer Actions (Copy, TTS Listen, Export, Share, Regenerate) */}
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
