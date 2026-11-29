import { useQuery } from '@tanstack/react-query';
import {
  Zap,
  BookOpen,
  ShieldCheck,
  WifiOff,
  MapPin,
  Languages,
  Cpu,
  GraduationCap,
} from 'lucide-react';
import { translationApi } from '../api/translation';
import { useAppStore } from '../stores/useAppStore';
import type { InputMode } from '../types/translation';
import { AnimatedHero } from '../components/AnimatedHero';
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

      {/* Animated 3-Column Hero Section matching reference HTML */}
      <AnimatedHero />

      <main className="relative z-10 mx-auto max-w-[1080px] px-4 pb-16 sm:px-6 mt-7">
        {/* Floating Translator Card */}
        <section
          aria-label="Translator"
          className="relative z-20 rounded-[28px] border border-[var(--mist)] bg-[var(--card-bg)]/90 p-4 shadow-[var(--sh)] backdrop-blur-lg sm:p-7 transition-all"
        >
          {/* Language Selection Row */}
          <div className="mb-4">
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

        {/* Guiding Patrons & Chief Mentor Institutional Honor Ribbon */}
        <section className="mt-14 sm:mt-16 text-center">
          <p className="text-[11px] font-bold uppercase tracking-widest text-[var(--steel)] mb-4">
            Under the Distinguished Guidance of
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 sm:gap-4">
            {/* Patron 1: Dr. Joseph A, SJ */}
            <div className="group flex items-center gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)]/90 px-4 py-2.5 shadow-xs backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--ink)] hover:shadow-sm">
              <img
                src="/portraits/dr-joseph.png"
                alt="Dr. Joseph A, SJ"
                width={32}
                height={32}
                className="h-8 w-8 rounded-xl object-cover grayscale ring-1 ring-black/10 dark:ring-white/10"
              />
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
            <div className="group flex items-center gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)]/90 px-4 py-2.5 shadow-xs backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--ink)] hover:shadow-sm">
              <img
                src="/portraits/dr-basil.png"
                alt="Dr. Basil Xavier S, SJ"
                width={32}
                height={32}
                className="h-8 w-8 rounded-xl object-cover grayscale ring-1 ring-black/10 dark:ring-white/10"
              />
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
            <div className="group flex items-center gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)]/90 px-4 py-2.5 shadow-xs backdrop-blur-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[var(--ink)] hover:shadow-sm">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-[#111111] p-1 ring-1 ring-white/10">
                <img
                  src="/anbu-tamil-mark.png"
                  alt="God of Anbu IoT"
                  width={24}
                  height={24}
                  className="h-6 w-6 object-contain"
                />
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
        </section>

        {/* Below the Fold: Core Product Principles (3 Cards) */}
        <section className="mt-16 border-t border-[var(--mist)] pt-16">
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

        {/* About the Anbu Tamil Project */}
        <section className="mt-16 rounded-3xl border border-[var(--mist)] bg-[var(--surface-raised)] p-8 text-center sm:p-12 shadow-sm">
          <span className="text-[11px] font-bold uppercase tracking-widest text-[var(--steel)]">
            Institutional Research &amp; Language AI
          </span>
          <h2 className="mt-2 text-2xl font-bold tracking-tight text-[var(--ink)] sm:text-3xl">
            About the Anbu Tamil Project
          </h2>
          <p className="mx-auto mt-4 max-w-3xl text-sm leading-relaxed text-[var(--steel)] sm:text-base">
            The <strong className="text-[var(--ink)] font-semibold">Anbu Tamil Project</strong> is a pioneering language intelligence initiative dedicated to Tamil language empowerment in the digital age. Conceived and nurtured at <strong className="text-[var(--ink)] font-semibold">Arul Anandar College (Autonomous)</strong> under the visionary guidance of Guiding Patrons <strong className="text-[var(--ink)] font-semibold">Dr. Joseph A, SJ</strong>, <strong className="text-[var(--ink)] font-semibold">Dr. Basil Xavier S, SJ</strong>, and Chief Mentor <strong className="text-[var(--ink)] font-semibold">God of Anbu IoT</strong>, the platform fuses state-of-the-art transformer neural networks with classical Tamil linguistic scholarship.
          </p>
          <p className="mx-auto mt-3 max-w-3xl text-xs leading-relaxed text-[var(--steel)] sm:text-sm">
            Whether deciphering ancient Sangam literature, transcribing regional spoken dialects, recognizing handwritten Tamil scripts via optical vision, or translating everyday conversational Tanglish, the Anbu Tamil project delivers cultural authenticity, poetic rhythm, and zero-friction communication across text, vision, and voice.
          </p>

          {/* Project Pillars Grid */}
          <div className="mx-auto mt-8 grid max-w-4xl grid-cols-1 gap-4 text-left sm:grid-cols-3">
            <div className="rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--surface-raised)] border border-[var(--mist)]">
                <Languages className="h-4.5 w-4.5 text-[var(--ink)]" />
              </div>
              <h4 className="text-sm font-bold text-[var(--ink)]">Tamil-First Neural Core</h4>
              <p className="mt-1.5 text-xs text-[var(--steel)] leading-relaxed">
                Trained specifically for Tamil linguistic nuances, morphological richness, Tanglish code-mixing, and 6 adaptive tonal styles.
              </p>
            </div>

            <div className="rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--surface-raised)] border border-[var(--mist)]">
                <Cpu className="h-4.5 w-4.5 text-[var(--ink)]" />
              </div>
              <h4 className="text-sm font-bold text-[var(--ink)]">Multimodal Vision &amp; Voice</h4>
              <p className="mt-1.5 text-xs text-[var(--steel)] leading-relaxed">
                End-to-end processing across raw text, printed &amp; handwritten document OCR, voice transcription, and real-time streaming audio.
              </p>
            </div>

            <div className="rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--surface-raised)] border border-[var(--mist)]">
                <GraduationCap className="h-4.5 w-4.5 text-[var(--ink)]" />
              </div>
              <h4 className="text-sm font-bold text-[var(--ink)]">Anbu IoT Mentorship</h4>
              <p className="mt-1.5 text-xs text-[var(--steel)] leading-relaxed">
                Fostered through student innovation, faculty research, and institutional patronage at Arul Anandar College.
              </p>
            </div>
          </div>

          {/* Institutional Location Lockup */}
          <div className="mx-auto mt-8 flex flex-col items-center justify-center gap-1.5 border-t border-[var(--mist)]/80 pt-6">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[var(--ink)]">
              <MapPin className="h-3.5 w-3.5 text-[var(--ink)]" />
              Institutional Home &amp; Location
            </span>
            <p className="text-sm font-bold tracking-wide text-[var(--ink)]">
              ARUL ANANDAR COLLEGE (AUTONOMOUS)
            </p>
            <p className="text-xs text-[var(--steel)]">
              Karumathur - 625 514, Madurai, Tamilnadu, India.
            </p>
          </div>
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
                <p className="font-bold text-[var(--ink)]">Anbu Tamil · Tamil Mandram</p>
                <p className="text-[11px] text-[var(--steel)]">© 2026 Anbu Tamil · Tamil-First AI</p>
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
              <span>Production v2.0</span>
            </div>
          </div>
        </footer>
      </main>
    </div>
  );
}
