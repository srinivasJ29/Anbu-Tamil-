import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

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
    name: 'God of Anbu IoT',
    role: 'Chief Mentor',
    imageWebp: '/portraits/god-of-anbu-iot.webp',
    imagePng: '/portraits/god-of-anbu-iot.png',
  },
];

export function AnimatedHero() {
  const [current, setCurrent] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  // Auto-advance every 3 seconds (9s complete cycle matching user requirement)
  useEffect(() => {
    if (isPaused) return;
    const timer = setInterval(() => {
      setCurrent((prev) => (prev + 1) % PATRON_SLIDES.length);
    }, 3000);
    return () => clearInterval(timer);
  }, [isPaused]);

  const slide = PATRON_SLIDES[current];

  return (
    <section
      aria-label="Institutional Patronage and Vision"
      className="hero-ref"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
    >
      {/* Column 1 (Left): College Lockup */}
      <div className="college flex flex-col items-center gap-3.5 text-center">
        <picture>
          <source srcSet="/college/college-crest.webp" type="image/webp" />
          <img
            className="crest"
            src="/college/college-crest.png"
            alt="Arul Anandar College emblem"
            width={560}
            height={591}
            loading="eager"
          />
        </picture>
        <div className="space-y-1">
          <b className="block font-extrabold text-[15px] tracking-wide text-[var(--ink)] leading-snug">
            ARUL ANANDAR COLLEGE (AUTONOMOUS)
          </b>
          <small className="block text-[13px] text-[var(--steel)]">
            Karumathur - 625 514, Madurai, Tamilnadu, India.
          </small>
        </div>
      </div>

      {/* Column 2 (Center): Editorial Display Headline */}
      <div className="self-center flex flex-col justify-center text-center">
        <h1 className="editorial-hero-title text-[var(--ink)]">
          Translate anything.{' '}
          <span className="block text-[var(--steel)]">Understand everything.</span>
        </h1>
      </div>

      {/* Column 3 (Right): Rotating Patrons and Chief Mentor (3s per photo) */}
      <aside className="side flex flex-col items-center gap-4" aria-label="Arul Anandar College and mentors">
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
                  className="absolute inset-0 bg-[var(--ink)] origin-left"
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
  );
}
