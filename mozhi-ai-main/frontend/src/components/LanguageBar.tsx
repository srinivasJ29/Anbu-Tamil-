import { useState, useRef, useEffect } from 'react';
import { ArrowLeftRight, ChevronDown, Search, Star, Sparkles, SlidersHorizontal } from 'lucide-react';
import { useAppStore } from '../stores/useAppStore';
import type { LanguageInfo, TranslationStyle } from '../api/types';

const STYLES: TranslationStyle[] = [
  'Natural',
  'Literal',
  'Professional',
  'Casual',
  'Academic',
  'Simplified',
];

interface LanguageDropdownProps {
  value: string;
  onChange: (code: string) => void;
  languages: LanguageInfo[];
  allowAuto?: boolean;
  label: string;
}

function LanguageDropdown({ value, onChange, languages, allowAuto, label }: LanguageDropdownProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const ref = useRef<HTMLDivElement>(null);
  const { recentLanguages, favoriteLanguages, toggleFavoriteLanguage } = useAppStore();

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const selected =
    value === 'auto'
      ? { code: 'auto', name: 'Auto Detect', native_name: 'தானியங்கு கண்டறிதல்' }
      : languages.find((l) => l.code === value) || { code: value, name: value.toUpperCase(), native_name: '' };

  const filtered = languages.filter(
    (l) =>
      l.name.toLowerCase().includes(query.toLowerCase()) ||
      l.native_name.toLowerCase().includes(query.toLowerCase()) ||
      l.code.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div ref={ref} className="relative flex-1">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label={label}
        aria-haspopup="listbox"
        aria-expanded={open}
        className="flex w-full items-center justify-between rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] px-4 py-2.5 text-left text-sm font-semibold text-[var(--ink)] transition-all hover:border-[var(--ink)] focus:outline-none focus:ring-2 focus:ring-[var(--ink)]"
      >
        <div className="flex items-center gap-2 truncate">
          {value === 'auto' && <Sparkles className="h-3.5 w-3.5 shrink-0 text-[var(--steel)]" />}
          <span className="truncate">{selected.name}</span>
          {selected.native_name && value !== 'auto' && (
            <span className="hidden text-xs text-[var(--steel)] sm:inline font-normal font-tamil">
              ({selected.native_name})
            </span>
          )}
        </div>
        <ChevronDown className="h-4 w-4 shrink-0 text-[var(--steel)] transition-transform" />
      </button>

      {open && (
        <div className="absolute left-0 right-0 z-50 mt-1.5 max-h-80 overflow-hidden rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] shadow-xl animate-in fade-in duration-150">
          <div className="flex items-center gap-2 border-b border-[var(--mist)] px-3.5 py-2.5 bg-[var(--surface-raised)]">
            <Search className="h-4 w-4 text-[var(--steel)]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search language or code..."
              autoFocus
              className="w-full bg-transparent text-sm text-[var(--ink)] outline-none placeholder:text-[var(--steel)]"
            />
          </div>

          <div className="max-h-64 overflow-y-auto p-1.5 space-y-0.5">
            {allowAuto && !query && (
              <button
                type="button"
                onClick={() => {
                  onChange('auto');
                  setOpen(false);
                }}
                className={`flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm transition-colors ${
                  value === 'auto'
                    ? 'bg-[var(--ink)] font-bold text-[var(--bg)]'
                    : 'text-[var(--ink)] hover:bg-[var(--mist)]/20'
                }`}
              >
                <Sparkles className="h-3.5 w-3.5" />
                <span>Auto Detect</span>
              </button>
            )}

            {!query && recentLanguages.length > 0 && (
              <div className="px-3 py-1.5 text-[10px] font-bold uppercase tracking-wider text-[var(--steel)]">
                Recent Languages
              </div>
            )}

            {filtered.map((lang) => {
              const isFav = favoriteLanguages.includes(lang.code);
              const isSelected = value === lang.code;
              return (
                <div
                  key={lang.code}
                  className={`flex items-center justify-between rounded-xl px-3 py-2 text-sm transition-colors ${
                    isSelected
                      ? 'bg-[var(--ink)] font-bold text-[var(--bg)]'
                      : 'text-[var(--ink)] hover:bg-[var(--mist)]/20'
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => {
                      onChange(lang.code);
                      setOpen(false);
                      setQuery('');
                    }}
                    className="flex flex-1 items-center gap-2 text-left truncate"
                  >
                    <span>{lang.name}</span>
                    <span className="text-xs text-[var(--steel)] font-normal font-tamil">
                      {lang.native_name}
                    </span>
                  </button>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleFavoriteLanguage(lang.code);
                    }}
                    aria-label={`Favorite ${lang.name}`}
                    className="p-1 text-[var(--steel)] hover:text-[var(--ink)] transition-colors"
                  >
                    <Star
                      className={`h-3.5 w-3.5 ${
                        isFav
                          ? 'fill-[var(--ink)] text-[var(--ink)]'
                          : 'stroke-[var(--steel)]'
                      }`}
                    />
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export function LanguageBar({ languages }: { languages: LanguageInfo[] }) {
  const {
    sourceLanguage,
    targetLanguage,
    detectedLanguage,
    style,
    setSourceLanguage,
    setTargetLanguage,
    swapLanguages,
    setStyle,
  } = useAppStore();

  const canSwap = sourceLanguage !== 'auto' || Boolean(detectedLanguage);
  const detectedName = detectedLanguage
    ? languages.find((l) => l.code === detectedLanguage)?.name || detectedLanguage.toUpperCase()
    : null;

  return (
    <div className="space-y-3">
      {/* Primary Language Controls Row */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 sm:gap-3">
        <LanguageDropdown
          label="Source Language"
          value={sourceLanguage}
          onChange={setSourceLanguage}
          languages={languages}
          allowAuto
        />

        <div className="flex items-center justify-center">
          <button
            type="button"
            onClick={swapLanguages}
            disabled={!canSwap}
            title={canSwap ? 'Swap source and target languages' : 'Select a source language to swap'}
            aria-label="Swap source and target languages"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)] disabled:cursor-not-allowed disabled:opacity-30 transition-all focus:outline-none focus:ring-2 focus:ring-[var(--ink)]"
          >
            <ArrowLeftRight className="h-4 w-4" />
          </button>
        </div>

        <LanguageDropdown
          label="Target Language"
          value={targetLanguage}
          onChange={setTargetLanguage}
          languages={languages}
        />
      </div>

      {/* Auto-detected Language Chip & Style Selector Row */}
      <div className="flex flex-wrap items-center justify-between gap-2.5 pt-1">
        {/* Left: Auto Detect Badge */}
        {sourceLanguage === 'auto' && (
          <div className="flex items-center gap-1.5 text-xs text-[var(--steel)]">
            <Sparkles className="h-3.5 w-3.5 text-[var(--ink)]" />
            <span>
              Detected:{' '}
              <strong className="text-[var(--ink)] font-semibold">
                {detectedName || 'Awaiting input…'}
              </strong>
            </span>
          </div>
        )}

        {/* Right: Style Chips (Natural / Literal / Professional / Casual / Academic / Simplified) */}
        <div className="flex items-center gap-1 overflow-x-auto pb-1 sm:ml-auto">
          <span className="hidden sm:inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-[var(--steel)] mr-1">
            <SlidersHorizontal className="h-3 w-3" />
            Style:
          </span>
          {STYLES.map((st) => {
            const active = style === st;
            return (
              <button
                key={st}
                type="button"
                onClick={() => setStyle(st)}
                aria-pressed={active}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold tracking-wide transition-all ${
                  active
                    ? 'bg-[var(--ink)] text-[var(--bg)] shadow-xs'
                    : 'border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)]'
                }`}
              >
                {st}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
