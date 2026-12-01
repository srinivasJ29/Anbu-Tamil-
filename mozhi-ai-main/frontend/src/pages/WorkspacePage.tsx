import { useQuery } from '@tanstack/react-query';
import {
  WifiOff,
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
import { TamilIntelligenceCore } from '../components/TamilIntelligenceCore';
import { ThirukkuralExperience } from '../features/thirukkural/ThirukkuralExperience';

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
      {/* Frosted Botanical Backdrop & Warm Radiant Colorful Glow */}
      <div className="hero-botanical-backdrop" aria-hidden="true" />
      <div
        className="pointer-events-none absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-7xl h-[600px] bg-[radial-gradient(ellipse_65%_50%_at_50%_0%,rgba(245,158,11,0.22),rgba(139,92,246,0.12),transparent_70%)]"
        aria-hidden="true"
      />

      {/* Offline Alert Banner */}
      {isOffline && (
        <div className="relative z-20 flex items-center justify-center gap-2 border-b border-amber-500/30 bg-amber-500/10 py-2.5 text-center text-xs font-semibold text-amber-300 backdrop-blur-md">
          <WifiOff className="h-4 w-4" />
          <span>Offline Language Mode Active. Standalone client translation and Thirukkural database are ready.</span>
        </div>
      )}

      {/* 3D Multilingual Hero Section with Rotating Patrons & Institutional Crests */}
      <AnimatedHero />

      <main className="relative z-10 mx-auto max-w-[1120px] px-4 pb-20 sm:px-6 mt-6 space-y-14">
        {/* Floating Translator Card with Modern Liquid Glass */}
        <section
          aria-label="Translator Workspace"
          className="relative z-20 rounded-[32px] border border-white/20 dark:border-white/10 bg-white/75 dark:bg-[#0c102a]/80 p-5 shadow-[0_20px_70px_-15px_rgba(245,158,11,0.2)] backdrop-blur-2xl sm:p-8 transition-all"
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

        {/* Section: Tamil Language Core (3D Holographic Sphere) */}
        <section aria-label="Tamil Language Core" className="scroll-mt-20">
          <TamilIntelligenceCore />
        </section>

        {/* Section: Thirukkural Literary Sanctorum (1,330 Couplets) */}
        <section aria-label="Thirukkural Classical Experience" className="scroll-mt-20">
          <ThirukkuralExperience />
        </section>

        {/* About the Anbu Tamil Project */}
        <section className="rounded-3xl border border-white/15 bg-gradient-to-br from-[#0c102a]/80 via-[#101538]/80 to-[#070b20]/90 p-8 text-center sm:p-12 shadow-2xl backdrop-blur-2xl">
          <span className="text-[11px] font-bold uppercase tracking-widest text-amber-400 font-mono">
            Institutional Research &amp; Language Excellence
          </span>
          <h2 className="mt-2 text-2xl font-bold tracking-tight text-white sm:text-3xl">
            About the Anbu Tamil Project
          </h2>
          <p className="mx-auto mt-4 max-w-3xl text-sm leading-relaxed text-neutral-300 sm:text-base">
            The <strong className="text-white font-semibold">Anbu Tamil Project</strong> is a pioneering language and cultural initiative dedicated to Tamil language empowerment in the digital age. Conceived and nurtured at <strong className="text-white font-semibold">Arul Anandar College (Autonomous)</strong> under the visionary guidance of Guiding Patrons <strong className="text-white font-semibold">Dr. Joseph A, SJ</strong>, <strong className="text-white font-semibold">Dr. Basil Xavier S, SJ</strong>, and Chief Mentor <strong className="text-white font-semibold">Dr. M. Anbarasu (God of Anbu IoT)</strong>, the platform fuses advanced language technology with classical Tamil linguistic scholarship.
          </p>
          <p className="mx-auto mt-3 max-w-3xl text-xs leading-relaxed text-neutral-400 sm:text-sm">
            Whether deciphering ancient Sangam literature, transcribing regional spoken dialects, recognizing handwritten Tamil scripts via optical vision, or translating everyday conversational Tanglish, the Anbu Tamil project delivers cultural authenticity, poetic rhythm, and zero-friction communication across text, vision, and voice.
          </p>

          {/* Project Pillars Grid */}
          <div className="mx-auto mt-8 grid max-w-4xl grid-cols-1 gap-4 text-left sm:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-md">
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/20 border border-amber-500/30 text-amber-400">
                <Languages className="h-5 w-5" />
              </div>
              <h4 className="text-sm font-bold text-white">Tamil-First Language Core</h4>
              <p className="mt-1.5 text-xs text-neutral-300 leading-relaxed">
                Crafted specifically for Tamil linguistic nuances, morphological richness, Tanglish code-mixing, and 6 adaptive tonal styles.
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-md">
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/20 border border-cyan-500/30 text-cyan-400">
                <Cpu className="h-5 w-5" />
              </div>
              <h4 className="text-sm font-bold text-white">Multimodal Vision &amp; Voice</h4>
              <p className="mt-1.5 text-xs text-neutral-300 leading-relaxed">
                End-to-end processing across raw text, printed &amp; handwritten document OCR, voice transcription, and real-time streaming audio.
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-md">
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/20 border border-violet-500/30 text-violet-400">
                <GraduationCap className="h-5 w-5" />
              </div>
              <h4 className="text-sm font-bold text-white">Anbu IoT Mentorship</h4>
              <p className="mt-1.5 text-xs text-neutral-300 leading-relaxed">
                Developed in synergy with the Anbu IoT Research Lab, advancing Tamil language preservation and accessible language tools for global users.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
