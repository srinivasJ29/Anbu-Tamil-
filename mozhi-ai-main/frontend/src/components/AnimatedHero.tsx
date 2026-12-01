import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { MultilingualScene3D } from './MultilingualScene3D';

interface PatronSlide {
  id: string;
  name: string;
  role: string;
  imageWebp: string;
  imagePng: string;
}

const PATRON_SLIDES: PatronSlide[] = [
  {
    id: 'patron-1',
    name: 'Dr. Joseph A, SJ',
    role: 'Guiding Patron',
    imageWebp: '/portraits/dr-joseph.webp',
    imagePng: '/portraits/dr-joseph.png',
  },
  {
    id: 'patron-2',
    name: 'Dr. Basil Xavier S, SJ',
    role: 'Guiding Patron',
    imageWebp: '/portraits/dr-basil.webp',
    imagePng: '/portraits/dr-basil.png',
  },
  {
    id: 'patron-3',
    name: 'Dr. M. Anbarasu',
    role: 'God of Anbu IoT · Chief Mentor',
    imageWebp: '/portraits/god-of-anbu-iot.webp',
    imagePng: '/portraits/god-of-anbu-iot.png',
  },
];

export function AnimatedHero() {
  const [current, setCurrent] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  // Auto-advance every 3 seconds (9s complete cycle)
  useEffect(() => {
    if (isPaused) return;
    const timer = setInterval(() => {
      setCurrent((prev) => (prev + 1) % PATRON_SLIDES.length);
    }, 3000);
    return () => clearInterval(timer);
  }, [isPaused]);

  const slide = PATRON_SLIDES[current];

  return (
    <div className="relative w-full overflow-hidden pt-4 pb-2">
      {/* 3D Multilingual Floating Universe Layer in the background */}
      <div className="absolute inset-0 z-0 opacity-80 pointer-events-none">
        <MultilingualScene3D />
      </div>

      <section
        aria-label="Institutional Patronage and Vision"
        className="hero-ref relative z-10"
        onMouseEnter={() => setIsPaused(true)}
        onMouseLeave={() => setIsPaused(false)}
      >
        {/* Column 1 (Left): College & Anbu IoT Lockup Side by Side */}
        <div className="college flex flex-col items-center gap-3 text-center rounded-3xl border border-white/10 bg-white/5 p-4 backdrop-blur-xl shadow-lg">
          <div className="flex items-center justify-center gap-2.5 sm:gap-3">
            {/* College Crest */}
            <div className="side-logo-container group" title="Arul Anandar College (Autonomous)">
              <picture>
                <source srcSet="/college/college-crest.webp" type="image/webp" />
                <img
                  className="side-logo-img"
                  src="/college/college-crest.png"
                  alt="Arul Anandar College emblem"
                  width={105}
                  height={105}
                  loading="eager"
                />
              </picture>
            </div>

            {/* Golden Junction Divider */}
            <span className="text-sm font-bold text-amber-500/80 select-none">✕</span>

            {/* Anbu IoT Logo */}
            <div className="side-logo-container group" title="Anbu IoT Research & Innovation">
              <picture>
                <source srcSet="/college/anbuiot-logo.webp" type="image/webp" />
                <img
                  className="side-logo-img object-contain p-1"
                  src="/college/anbuiot-logo.png"
                  alt="Anbu IoT Logo"
                  width={105}
                  height={105}
                  loading="eager"
                />
              </picture>
            </div>
          </div>

          <div className="space-y-1 max-w-[280px]">
            <b className="block font-extrabold text-[13px] tracking-wide text-[var(--ink)] leading-snug">
              ARUL ANANDAR COLLEGE (AUTONOMOUS)
            </b>
            <div className="text-[11px] font-bold text-amber-600 dark:text-amber-400 uppercase tracking-wider">
              In Association with Anbu IoT
            </div>
            <small className="block text-[11px] text-[var(--steel)]">
              Karumathur - 625 514, Madurai, Tamil Nadu.
            </small>
          </div>
        </div>

        {/* Column 2 (Center): Editorial Holographic Headline */}
        <div className="self-center flex flex-col justify-center text-center px-2 py-4">
          {/* Official Tagline Pill */}
          <div className="inline-flex items-center justify-center px-4 py-1.5 rounded-full border border-amber-500/30 bg-amber-500/10 self-center mb-3 shadow-[0_0_20px_rgba(245,158,11,0.2)]">
            <span className="text-xs sm:text-[13px] font-bold tracking-wide text-amber-600 dark:text-amber-300 text-center">
              தமிழின் அழகு. உலகின் மொழி.
            </span>
          </div>

          <h1 className="editorial-hero-title">
            <span className="bg-gradient-to-r from-amber-500 via-orange-500 to-rose-600 bg-clip-text text-transparent font-black drop-shadow-[0_2px_15px_rgba(245,158,11,0.3)]">
              Translate anything.
            </span>{' '}
            <span className="block bg-gradient-to-r from-neutral-900 via-neutral-700 to-neutral-500 dark:from-white dark:via-neutral-200 dark:to-neutral-400 bg-clip-text text-transparent">
              Understand everything.
            </span>
          </h1>
          <p className="mt-2 text-xs sm:text-sm text-[var(--steel)] max-w-xl mx-auto font-medium leading-relaxed">
            Language, Literature, Culture and Connection — Sophisticated multimodal Tamil &amp; global translation across classical literature, optical document recognition, handwriting analysis, and conversational speech.
          </p>
        </div>

        {/* Column 3 (Right): Rotating Patrons and Chief Mentor (3s per photo) */}
        <aside className="side flex flex-col items-center gap-4 rounded-3xl border border-white/10 bg-white/5 p-4 backdrop-blur-xl shadow-lg" aria-label="Arul Anandar College and mentors">
          <div className="pf relative" role="img" aria-label="Guiding patrons and chief mentor">
            <AnimatePresence mode="wait">
              <motion.div
                key={slide.id}
                initial={{ opacity: 0, y: 16, filter: 'blur(8px)', scale: 1.04 }}
                animate={{ opacity: 1, y: 0, filter: 'blur(0px)', scale: 1 }}
                exit={{ opacity: 0, y: -16, filter: 'blur(6px)', scale: 1.02 }}
                transition={{ duration: 0.38, ease: [0.16, 1, 0.3, 1] }}
                className="absolute inset-0"
              >
                <picture>
                  <source srcSet={slide.imageWebp} type="image/webp" />
                  <img
                    src={slide.imagePng}
                    alt={slide.name}
                    className="ph-img"
                    loading="eager"
                  />
                </picture>
                <div className="cap">
                  <b className="block font-semibold text-white text-sm">{slide.name}</b>
                  <small className="block text-neutral-300 text-xs">{slide.role}</small>
                </div>
              </motion.div>
            </AnimatePresence>
          </div>

          {/* 3 Progress Dots / Bars (3s duration each) */}
          <div className="dots" aria-hidden="true">
            {PATRON_SLIDES.map((s, idx) => (
              <button
                key={s.id}
                type="button"
                onClick={() => setCurrent(idx)}
                aria-label={`Jump to ${s.name}`}
                className="h-[3px] w-7 rounded-xs bg-[var(--mist)] hover:bg-[var(--steel)] relative overflow-hidden transition-colors duration-200 cursor-pointer"
              >
                {idx === current ? (
                  <motion.div
                    key={`progress-${idx}-${isPaused}`}
                    className="absolute inset-0 bg-gradient-to-r from-amber-500 to-orange-500 origin-left"
                    initial={{ scaleX: 0 }}
                    animate={{ scaleX: 1 }}
                    transition={{ duration: isPaused ? 0 : 3, ease: 'linear' }}
                  />
                ) : null}
              </button>
            ))}
          </div>
        </aside>
      </section>
    </div>
  );
}
