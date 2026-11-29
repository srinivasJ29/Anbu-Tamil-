import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronLeft, ChevronRight, Sparkles, GraduationCap } from 'lucide-react';

interface HeroSlide {
  id: string;
  tag: string;
  line1: string;
  line2: string;
  description: string;
  patron: {
    name: string;
    role: string;
    imageWebp: string;
    imagePng: string;
    isMentor?: boolean;
  };
}

const SLIDES: HeroSlide[] = [
  {
    id: 'slide-1',
    tag: 'TAMIL-FIRST NEURAL PLATFORM',
    line1: 'Translate anything.',
    line2: 'Understand everything.',
    description:
      'High-precision neural translation designed specifically for Tamil, Tanglish, and global languages. Faithful to cultural nuance, classical syntax, and conversational cadence.',
    patron: {
      name: 'Dr. Joseph A, SJ',
      role: 'Guiding Patron',
      imageWebp: '/portraits/dr-joseph.webp',
      imagePng: '/portraits/dr-joseph.png',
    },
  },
  {
    id: 'slide-2',
    tag: 'CLASSICAL & COLLOQUIAL SYNTAX',
    line1: 'Bridge cultures.',
    line2: 'Preserve everything.',
    description:
      'Trained on Sangam literary meter, classical Tamil syntax, and contemporary colloquial dialogue with sub-second neural inference.',
    patron: {
      name: 'Dr. Basil Xavier S, SJ',
      role: 'Guiding Patron',
      imageWebp: '/portraits/dr-basil.webp',
      imagePng: '/portraits/dr-basil.png',
    },
  },
  {
    id: 'slide-3',
    tag: 'RESEARCH & SCHOLARSHIP',
    line1: 'Linguistic intelligence.',
    line2: 'Empower everything.',
    description:
      'Engineered by Anbu IoT to eliminate communication friction across text, vision OCR, spoken audio, and real-time live conversations.',
    patron: {
      name: 'God of Anbu IoT',
      role: 'Chief Mentor',
      imageWebp: '/portraits/god-of-anbu-iot.webp',
      imagePng: '/portraits/god-of-anbu-iot.png',
      isMentor: true,
    },
  },
];

export function AnimatedHero() {
  const [current, setCurrent] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  // Auto-advance slides every 6.5s unless paused
  useEffect(() => {
    if (isPaused) return;
    const timer = setInterval(() => {
      setCurrent((prev) => (prev + 1) % SLIDES.length);
    }, 6500);
    return () => clearInterval(timer);
  }, [isPaused]);

  const slide = SLIDES[current];

  const handlePrev = () => {
    setCurrent((prev) => (prev - 1 + SLIDES.length) % SLIDES.length);
  };

  const handleNext = () => {
    setCurrent((prev) => (prev + 1) % SLIDES.length);
  };

  return (
    <section
      aria-label="Editorial Hero Showcase"
      className="relative mx-auto max-w-6xl px-4 pt-6 pb-16 sm:px-6 sm:pt-10 sm:pb-24 lg:px-8"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
    >
      <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-12">
        {/* Left Column: Animated Headline & Meta (7 cols) */}
        <div className="flex flex-col justify-center text-center lg:col-span-7 lg:text-left">
          {/* Top Brand Pill */}
          <div className="mx-auto mb-4 inline-flex items-center gap-2.5 rounded-full border border-[var(--mist)] bg-[var(--surface-raised)]/90 px-3.5 py-1 text-xs font-semibold text-[var(--steel)] shadow-2xs backdrop-blur-sm lg:mx-0">
            <span className="h-1.5 w-1.5 rounded-full bg-[var(--ink)]" />
            <span className="tracking-wider uppercase text-[11px]">{slide.tag}</span>
          </div>

          {/* Animated Headline */}
          <div className="min-h-[140px] sm:min-h-[160px] lg:min-h-[190px]">
            <AnimatePresence mode="wait">
              <motion.div
                key={slide.id + '-heading'}
                initial={{ opacity: 0, y: 14, filter: 'blur(6px)' }}
                animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
                exit={{ opacity: 0, y: -12, filter: 'blur(4px)' }}
                transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              >
                <h1 className="editorial-hero-title text-[var(--ink)]">
                  {slide.line1}
                  <br />
                  <span className="text-[var(--steel)]">{slide.line2}</span>
                </h1>
              </motion.div>
            </AnimatePresence>
          </div>

          {/* Description */}
          <div className="min-h-[64px] sm:min-h-[56px]">
            <AnimatePresence mode="wait">
              <motion.p
                key={slide.id + '-desc'}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.45, ease: 'easeOut' }}
                className="mx-auto max-w-xl text-sm leading-relaxed text-[var(--steel)] sm:text-base lg:mx-0"
              >
                {slide.description}
              </motion.p>
            </AnimatePresence>
          </div>

          {/* Slide Navigation Controls & Indicators */}
          <div className="mt-6 flex items-center justify-center gap-4 lg:justify-start">
            <div className="flex items-center gap-1.5">
              {SLIDES.map((s, index) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setCurrent(index)}
                  aria-label={`Jump to slide ${index + 1}: ${s.patron.name}`}
                  className={`h-2 rounded-full transition-all duration-300 ${
                    index === current
                      ? 'w-7 bg-[var(--ink)]'
                      : 'w-2 bg-[var(--mist)] hover:bg-[var(--steel)]'
                  }`}
                />
              ))}
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={handlePrev}
                aria-label="Previous hero slide"
                className="flex h-7 w-7 items-center justify-center rounded-lg border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)] transition-colors"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={handleNext}
                aria-label="Next hero slide"
                className="flex h-7 w-7 items-center justify-center rounded-lg border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)] transition-colors"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Right Column: Grayscale Portrait Showcase (5 cols) */}
        <div className="flex justify-center lg:col-span-5 lg:justify-end">
          <div className="relative w-full max-w-[340px] sm:max-w-[380px]">
            <AnimatePresence mode="wait">
              <motion.div
                key={slide.id + '-portrait'}
                initial={{ opacity: 0, scale: 0.95, filter: 'blur(8px)' }}
                animate={{ opacity: 1, scale: 1, filter: 'blur(0px)' }}
                exit={{ opacity: 0, scale: 0.97, filter: 'blur(6px)' }}
                transition={{ duration: 0.55, ease: [0.16, 1, 0.3, 1] }}
                className="group relative overflow-hidden rounded-3xl border border-[var(--mist)] bg-[var(--card-bg)] p-3 shadow-xl transition-all hover:shadow-2xl"
              >
                {/* Grayscale Portrait Container */}
                <div className="relative aspect-square w-full overflow-hidden rounded-2xl bg-[#0F0F0F]">
                  <picture>
                    <source srcSet={slide.patron.imageWebp} type="image/webp" />
                    <img
                      src={slide.patron.imagePng}
                      alt={slide.patron.name}
                      width={380}
                      height={380}
                      className="h-full w-full object-cover grayscale transition-transform duration-500 ease-out group-hover:scale-105"
                      loading="eager"
                    />
                  </picture>

                  {/* Gradient overlay for legibility */}
                  <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/85 via-black/20 to-transparent" />

                  {/* Institution Badge on Image */}
                  <div className="absolute top-3 right-3 flex items-center gap-1.5 rounded-full bg-black/60 px-3 py-1 text-[11px] font-semibold text-white/90 backdrop-blur-md border border-white/10">
                    {slide.patron.isMentor ? (
                      <Sparkles className="h-3 w-3 text-[#F5C518]" />
                    ) : (
                      <GraduationCap className="h-3 w-3 text-white/80" />
                    )}
                    <span>{slide.patron.role}</span>
                  </div>

                  {/* Bottom Attribution text overlay on portrait */}
                  <div className="absolute right-4 bottom-4 left-4 text-left">
                    <p className="text-base font-bold tracking-tight text-white drop-shadow-sm">
                      {slide.patron.name}
                    </p>
                    <p className="text-xs font-medium text-white/70">
                      {slide.patron.role} · Tamil Mandram
                    </p>
                  </div>
                </div>

                {/* Subtitle card below portrait */}
                <div className="mt-3 flex items-center justify-between px-2 py-1 text-xs text-[var(--steel)]">
                  <span className="font-semibold text-[var(--ink)]">Institutional Patronage</span>
                  <span className="font-mono text-[11px]">
                    0{current + 1} / 0{SLIDES.length}
                  </span>
                </div>
              </motion.div>
            </AnimatePresence>
          </div>
        </div>
      </div>
    </section>
  );
}
