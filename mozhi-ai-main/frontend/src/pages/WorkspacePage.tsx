import { useQuery } from '@tanstack/react-query';
import {
  Zap,
  BookOpen,
  ShieldCheck,
  WifiOff,
  GraduationCap,
  Sparkles,
} from 'lucide-react';
import { translationApi } from '../api/translation';
import { useAppStore } from '../stores/useAppStore';
import type { InputMode } from '../types/translation';
import { LanguageBar } from '../components/LanguageBar';
import { TextWorkspace } from '../features/text/TextWorkspace';
import { ImageWorkspace } from '../features/image/ImageWorkspace';
import { AudioWorkspace } from '../features/audio/AudioWorkspace';
import { LiveWorkspace } from '../features/live/LiveWorkspace';

export function WorkspacePage({ forceMode }: { forceMode?: InputMode }) {
  const { activeMode, isOffline } = useAppStore();
  const currentMode = forceMode || activeMode;

  const { data: languages = [] } = useQuery({
    queryKey: ['languages'],
    queryFn: translationApi.getLanguages,
    staleTime: 1000 * 60 * 60,
  });

  return (
    <div className="relative min-h-[calc(100vh-4rem)]">
      {/* Frosted Botanical Backdrop (desaturated, low opacity) */}
      <div className="hero-botanical-backdrop" aria-hidden="true" />

      {/* Offline Alert Banner */}
      {isOffline && (
        <div className="relative z-20 flex items-center justify-center gap-2 border-b border-[var(--ink)] bg-[var(--ink)] py-2 text-center text-xs font-semibold text-[var(--bg)]">
          <WifiOff className="h-4 w-4" />
          <span>You are currently offline. Translation requests will retry automatically when connection restores.</span>
        </div>
      )}

      <div className="relative z-10 mx-auto max-w-6xl px-4 pt-10 pb-20 sm:px-6 lg:px-8">
        {/* Editorial Hero Header */}
        <div className="mb-8 text-center sm:mb-12">
          {/* Brand Emblem Badge */}
          <div className="mb-5 inline-flex items-center gap-3 rounded-2xl bg-[#111111] p-2 pr-4 shadow-lg ring-1 ring-white/15 transition-transform hover:scale-[1.01]">
            <picture>
              <source srcSet="/anbu-tamil-mark.webp" type="image/webp" />
              <img
                src="/anbu-tamil-mark.png"
                alt="Anbu Tamil Logo"
                width={40}
                height={40}
                className="h-10 w-10 object-contain rounded-xl"
              />
            </picture>
            <div className="text-left">
              <span className="block text-xs font-bold tracking-tight text-white leading-tight">
                Anbu Tamil · அன்புத் தமிழ்
              </span>
              <span className="block text-[10px] uppercase tracking-wider text-[#9E9E9E] font-medium">
                Tamil-First Neural Intelligence
              </span>
            </div>
          </div>

          <h1 className="editorial-hero-title mt-2 text-[var(--ink)]">
            Translate anything.<br />
            <span className="text-[var(--steel)]">Understand everything.</span>
          </h1>

          <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-[var(--steel)] sm:text-base">
            High-precision neural translation designed specifically for Tamil, Tanglish, and global languages.
            Faithful to cultural nuance, classical syntax, and conversational cadence.
          </p>

          {/* Guiding Patrons & Mentors Honor Ribbon */}
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3 sm:gap-4">
            {/* Patron 1: Dr. Joseph A, SJ */}
            <div className="group flex items-center gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)]/85 px-4 py-2.5 shadow-xs backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--ink)] hover:shadow-sm">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] text-[var(--ink)]">
                <GraduationCap className="h-4 w-4" />
              </div>
              <div className="text-left">
                <p className="text-xs font-bold tracking-tight text-[var(--ink)]">
                  Dr. Joseph A, SJ
                </p>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--steel)]">
                  Guiding Patron
                </p>
              </div>
            </div>

            {/* Patron 2: Dr. Basil Xavier S, SJ */}
            <div className="group flex items-center gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)]/85 px-4 py-2.5 shadow-xs backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--ink)] hover:shadow-sm">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] text-[var(--ink)]">
                <GraduationCap className="h-4 w-4" />
              </div>
              <div className="text-left">
                <p className="text-xs font-bold tracking-tight text-[var(--ink)]">
                  Dr. Basil Xavier S, SJ
                </p>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--steel)]">
                  Guiding Patron
                </p>
              </div>
            </div>

            {/* Mentor: God of Anbu IoT */}
            <div className="group flex items-center gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)]/85 px-4 py-2.5 shadow-xs backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--ink)] hover:shadow-sm">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-[#111111] text-white ring-1 ring-white/10">
                <Sparkles className="h-4 w-4 text-[#F5C518]" />
              </div>
              <div className="text-left">
                <p className="text-xs font-bold tracking-tight text-[var(--ink)]">
                  God of Anbu IoT
                </p>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--steel)]">
                  Chief Mentor
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Elevated Translator Card (Overlapping Hero Edge) */}
        <section
          aria-label="Translator"
          className="rounded-3xl border border-[var(--mist)] bg-[var(--card-bg)] p-4 shadow-xl sm:p-6 lg:p-8"
        >
          {/* Language Selection Row */}
          <div className="mb-5">
            <LanguageBar languages={languages} />
          </div>

          {/* Active Workspace Module */}
          <div className="mt-2">
            {currentMode === 'text' && <TextWorkspace />}
            {currentMode === 'image' && <ImageWorkspace />}
            {currentMode === 'audio' && <AudioWorkspace />}
            {currentMode === 'live' && <LiveWorkspace />}
          </div>
        </section>

        {/* Below the Fold: Core Product Principles (3 Cards) */}
        <section className="mt-20 border-t border-[var(--mist)] pt-16">
          <div className="mb-8 text-center sm:text-left">
            <h2 className="text-xl font-bold tracking-tight text-[var(--ink)] sm:text-2xl">
              Engineered with Editorial Precision
            </h2>
            <p className="mt-1 text-xs text-[var(--steel)] sm:text-sm">
              Purpose-built architectures for linguistic fidelity and effortless communication.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
            {/* Principle 1: Fast */}
            <div className="flex flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-6 transition-all hover:border-[var(--ink)]">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)]">
                <Zap className="h-5 w-5 text-[var(--ink)]" />
              </div>
              <h3 className="text-base font-semibold text-[var(--ink)]">Sub-Second Speed</h3>
              <p className="mt-2 text-xs leading-relaxed text-[var(--steel)]">
                Optimized inference pipeline delivers low-latency translations for rapid typing, real-time audio streams, and OCR scans.
              </p>
            </div>

            {/* Principle 2: Tamil-First */}
            <div className="flex flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-6 transition-all hover:border-[var(--ink)]">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)]">
                <BookOpen className="h-5 w-5 text-[var(--ink)]" />
              </div>
              <h3 className="text-base font-semibold text-[var(--ink)]">Tamil-First Linguistics</h3>
              <p className="mt-2 text-xs leading-relaxed text-[var(--steel)]">
                Trained to recognize dialectal variations, classical Sangam poetic meter, colloquial Tanglish, and technical terminology.
              </p>
            </div>

            {/* Principle 3: Private */}
            <div className="flex flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-6 transition-all hover:border-[var(--ink)]">
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)]">
                <ShieldCheck className="h-5 w-5 text-[var(--ink)]" />
              </div>
              <h3 className="text-base font-semibold text-[var(--ink)]">Private by Architecture</h3>
              <p className="mt-2 text-xs leading-relaxed text-[var(--steel)]">
                Zero tracking, pure guest-first architecture, and client-side privacy. Translations exist solely in-memory and never persist.
              </p>
            </div>
          </div>
        </section>

        {/* Short About Section */}
        <section className="mt-16 rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)] p-8 text-center sm:p-10">
          <h2 className="text-lg font-bold tracking-tight text-[var(--ink)]">
            About Mozhi AI
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-xs leading-relaxed text-[var(--steel)] sm:text-sm">
            Mozhi AI bridges cultures through language intelligence. By uniting modern transformer models with deep Tamil linguistic scholarship, Mozhi AI delivers translations that preserve rhythm, respect idiom, and eliminate friction across text, vision, and voice.
          </p>
        </section>

        {/* Minimal Ink Editorial Footer */}
        <footer className="mt-20 border-t border-[var(--mist)] pt-10 pb-6 text-xs text-[var(--steel)]">
          <div className="flex flex-col items-center justify-between gap-6 sm:flex-row">
            {/* Brand Logo in Ink rounded badge */}
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#111111] p-1.5 shadow-sm ring-1 ring-white/15">
                <picture>
                  <source srcSet="/anbu-tamil-mark.webp" type="image/webp" />
                  <img
                    src="/anbu-tamil-mark.png"
                    alt="Anbu Tamil Logo"
                    width={28}
                    height={28}
                    className="h-7 w-7 object-contain"
                    loading="lazy"
                  />
                </picture>
              </div>
              <div>
                <p className="font-bold text-[var(--ink)]">Mozhi AI</p>
                <p className="text-[11px] text-[var(--steel)]">© 2026 Mozhi AI · Anbu Tamil</p>
              </div>
            </div>

            {/* Quick Links & Shortcuts Hint */}
            <div className="flex flex-wrap items-center gap-5 text-[11px]">
              <span className="flex items-center gap-1">
                <kbd className="rounded border border-[var(--mist)] px-1.5 py-0.5 font-mono">⌘K</kbd>
                <span>Command Hub</span>
              </span>
              <span>·</span>
              <span>Monochrome Noir Edition</span>
              <span>·</span>
              <span>v2.0 (Front-End Only)</span>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}
