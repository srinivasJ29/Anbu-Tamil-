import { useEffect, useRef, useState } from 'react';

interface FloatingWord {
  text: string;
  lang: string;
  script: string;
  color: string;
  glow: string;
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  rotX: number;
  rotY: number;
  rotZ: number;
  vRotX: number;
  vRotY: number;
}

const MULTILINGUAL_WORDS = [
  { text: 'வணக்கம்', lang: 'Tamil', script: 'தமிழ்', color: 'from-amber-400 to-orange-500', glow: 'rgba(245, 158, 11, 0.45)' },
  { text: 'அன்பு', lang: 'Tamil', script: 'தமிழ்', color: 'from-rose-400 to-pink-500', glow: 'rgba(244, 63, 94, 0.45)' },
  { text: 'அறம்', lang: 'Tamil', script: 'தமிழ்', color: 'from-amber-300 to-yellow-500', glow: 'rgba(234, 179, 8, 0.45)' },
  { text: 'அறிவு', lang: 'Tamil', script: 'தமிழ்', color: 'from-violet-400 to-purple-600', glow: 'rgba(139, 92, 246, 0.45)' },
  { text: 'சிந்தனை', lang: 'Tamil', script: 'தமிழ்', color: 'from-cyan-400 to-blue-500', glow: 'rgba(6, 182, 212, 0.45)' },
  { text: 'నమస్కారం', lang: 'Telugu', script: 'తెలుగు', color: 'from-emerald-400 to-teal-500', glow: 'rgba(16, 185, 129, 0.45)' },
  { text: 'ప్రేమ', lang: 'Telugu', script: 'తెలుగు', color: 'from-pink-400 to-rose-500', glow: 'rgba(236, 72, 153, 0.45)' },
  { text: 'नमस्ते', lang: 'Hindi', script: 'हिन्दी', color: 'from-amber-400 to-orange-600', glow: 'rgba(249, 115, 22, 0.45)' },
  { text: 'ज्ञान', lang: 'Hindi', script: 'हिन्दी', color: 'from-indigo-400 to-violet-500', glow: 'rgba(99, 102, 241, 0.45)' },
  { text: 'നമസ്കാരം', lang: 'Malayalam', script: 'മലയാളം', color: 'from-teal-400 to-cyan-500', glow: 'rgba(20, 184, 166, 0.45)' },
  { text: 'ಸ್ನೇಹ', lang: 'Kannada', script: 'ಕನ್ನಡ', color: 'from-yellow-400 to-amber-500', glow: 'rgba(234, 179, 8, 0.45)' },
  { text: 'নমস্কার', lang: 'Bengali', script: 'বাংলা', color: 'from-orange-400 to-red-500', glow: 'rgba(239, 68, 68, 0.45)' },
  { text: 'Literature', lang: 'English', script: 'English', color: 'from-sky-400 to-blue-600', glow: 'rgba(14, 165, 233, 0.45)' },
  { text: 'Harmony', lang: 'English', script: 'English', color: 'from-violet-400 to-fuchsia-500', glow: 'rgba(168, 85, 247, 0.45)' },
  { text: 'سلام', lang: 'Arabic', script: 'العربية', color: 'from-emerald-400 to-green-600', glow: 'rgba(34, 197, 94, 0.45)' },
  { text: '智慧', lang: 'Chinese', script: '中文', color: 'from-red-400 to-amber-500', glow: 'rgba(239, 68, 68, 0.45)' },
  { text: '調和', lang: 'Japanese', script: '日本語', color: 'from-fuchsia-400 to-pink-500', glow: 'rgba(217, 70, 239, 0.45)' },
  { text: '평화', lang: 'Korean', script: '한국어', color: 'from-cyan-400 to-teal-500', glow: 'rgba(6, 182, 212, 0.45)' },
  { text: 'Sagesse', lang: 'French', script: 'Français', color: 'from-blue-400 to-indigo-500', glow: 'rgba(59, 130, 246, 0.45)' },
  { text: 'Sabiduría', lang: 'Spanish', script: 'Español', color: 'from-amber-400 to-rose-500', glow: 'rgba(245, 158, 11, 0.45)' },
];

export function MultilingualScene3D() {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const wordsRef = useRef<FloatingWord[]>([]);
  const [, setTick] = useState(0);

  // Mouse parallax target & current
  const mouseRef = useRef({ x: 0, y: 0, targetX: 0, targetY: 0 });
  const isVisibleRef = useRef(true);

  useEffect(() => {
    // Check user preference for reduced motion
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const isMobile = window.innerWidth < 768;
    const wordList = isMobile ? MULTILINGUAL_WORDS.slice(0, 11) : MULTILINGUAL_WORDS;

    // Initialize 3D words
    wordsRef.current = wordList.map((item, idx) => {
      const angle = (idx / wordList.length) * Math.PI * 2;
      const radius = 280 + (idx % 3) * 110;
      return {
        ...item,
        x: Math.cos(angle) * radius + (Math.random() - 0.5) * 80,
        y: Math.sin(angle) * (radius * 0.42) + (Math.random() - 0.5) * 60,
        z: -350 + (idx % 5) * 140, // Range -350 to +350
        vx: (Math.random() - 0.5) * 0.35,
        vy: (Math.random() - 0.5) * 0.25,
        vz: (Math.random() - 0.5) * 0.4,
        rotX: (Math.random() - 0.5) * 20,
        rotY: (Math.random() - 0.5) * 30,
        rotZ: (Math.random() - 0.5) * 15,
        vRotX: (Math.random() - 0.5) * 0.15,
        vRotY: (Math.random() - 0.5) * 0.2,
      };
    });

    // Mouse move parallax listener
    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const normX = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
      const normY = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
      mouseRef.current.targetX = normX * 35; // degrees/pixels
      mouseRef.current.targetY = normY * 25;
    };

    window.addEventListener('mousemove', handleMouseMove, { passive: true });

    // Intersection observer to pause off-screen animation
    const observer = new IntersectionObserver(([entry]) => {
      isVisibleRef.current = entry.isIntersecting;
    }, { threshold: 0.05 });

    if (containerRef.current) {
      observer.observe(containerRef.current);
    }

    // Canvas background stardust particle simulation
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    let animationId: number;

    const particleCount = isMobile ? 32 : 68;
    const particles = Array.from({ length: particleCount }).map(() => ({
      x: Math.random() * (canvas?.width || 1000),
      y: Math.random() * (canvas?.height || 600),
      z: Math.random() * 800 + 100,
      size: Math.random() * 2 + 1,
      color: ['#f59e0b', '#8b5cf6', '#06b6d4', '#ec4899', '#10b981'][Math.floor(Math.random() * 5)],
      alpha: Math.random() * 0.6 + 0.2,
      vx: (Math.random() - 0.5) * 0.4,
      vy: (Math.random() - 0.5) * 0.3,
      pulse: Math.random() * Math.PI,
    }));

    const resizeCanvas = () => {
      if (!canvas || !containerRef.current) return;
      canvas.width = containerRef.current.clientWidth;
      canvas.height = containerRef.current.clientHeight;
    };
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas, { passive: true });

    let lastTime = performance.now();
    let frameCounter = 0;

    const renderLoop = (time: number) => {
      const dt = Math.min((time - lastTime) / 1000, 0.1);
      lastTime = time;

      if (isVisibleRef.current && !prefersReducedMotion) {
        // Smooth parallax damping
        mouseRef.current.x += (mouseRef.current.targetX - mouseRef.current.x) * 0.05;
        mouseRef.current.y += (mouseRef.current.targetY - mouseRef.current.y) * 0.05;

        // 1. Update Canvas Particles
        if (ctx && canvas) {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          const cx = canvas.width / 2;
          const cy = canvas.height / 2;

          for (const p of particles) {
            p.x += p.vx;
            p.y += p.vy;
            p.pulse += 0.03;

            if (p.x < 0) p.x = canvas.width;
            if (p.x > canvas.width) p.x = 0;
            if (p.y < 0) p.y = canvas.height;
            if (p.y > canvas.height) p.y = 0;

            const scale = 500 / (500 + p.z);
            const px = cx + (p.x - cx) * scale - mouseRef.current.x * 0.3 * scale;
            const py = cy + (p.y - cy) * scale - mouseRef.current.y * 0.3 * scale;
            const dynamicAlpha = p.alpha * (0.6 + 0.4 * Math.sin(p.pulse));

            ctx.beginPath();
            ctx.arc(px, py, p.size * scale, 0, Math.PI * 2);
            ctx.fillStyle = p.color;
            ctx.globalAlpha = dynamicAlpha;
            ctx.shadowBlur = 10 * scale;
            ctx.shadowColor = p.color;
            ctx.fill();
            ctx.shadowBlur = 0;
          }
          ctx.globalAlpha = 1.0;
        }

        // 2. Update 3D Floating Words Trajectories
        const boundX = isMobile ? 220 : 520;
        const boundY = 160;
        const boundZMin = -450;
        const boundZMax = 320;

        for (const w of wordsRef.current) {
          w.x += w.vx * (dt * 60);
          w.y += w.vy * (dt * 60);
          w.z += w.vz * (dt * 60);
          w.rotX += w.vRotX * (dt * 60);
          w.rotY += w.vRotY * (dt * 60);

          // Bounce or wrap gracefully
          if (w.x > boundX || w.x < -boundX) w.vx *= -1;
          if (w.y > boundY || w.y < -boundY) w.vy *= -1;
          if (w.z > boundZMax || w.z < boundZMin) w.vz *= -1;
        }

        frameCounter++;
        // Trigger React re-render for CSS 3D positions at ~45-60fps
        if (frameCounter % 2 === 0) {
          setTick(time);
        }
      }

      animationId = requestAnimationFrame(renderLoop);
    };

    animationId = requestAnimationFrame(renderLoop);

    return () => {
      cancelAnimationFrame(animationId);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('resize', resizeCanvas);
      observer.disconnect();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="relative w-full h-[380px] sm:h-[440px] md:h-[480px] overflow-hidden select-none pointer-events-none"
      style={{ perspective: '1100px', perspectiveOrigin: '50% 50%' }}
      aria-hidden="true"
    >
      {/* Dynamic Stardust Canvas */}
      <canvas
        ref={canvasRef}
        className="absolute inset-0 w-full h-full pointer-events-none z-0 opacity-80"
      />

      {/* Deep Space Ambient Nebulae */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[340px] bg-gradient-to-tr from-violet-600/15 via-amber-500/10 to-cyan-500/15 rounded-full blur-[100px] pointer-events-none" />

      {/* 3D Words Spatial Stage */}
      <div
        className="absolute inset-0 flex items-center justify-center pointer-events-none z-10"
        style={{
          transformStyle: 'preserve-3d',
          transform: `rotateY(${mouseRef.current.x * 0.4}deg) rotateX(${-mouseRef.current.y * 0.3}deg)`,
          transition: 'transform 0.1s ease-out',
        }}
      >
        {wordsRef.current.map((w, i) => {
          // Perspective calculation: scale and depth of field
          const focalLength = 800;
          const scale = Math.max(0.45, Math.min(1.4, focalLength / (focalLength - w.z)));
          // Blur based on distance from focal plane (z = 0)
          const depthBlur = Math.abs(w.z) > 180 ? Math.min(3.5, (Math.abs(w.z) - 180) / 75) : 0;
          const opacity = Math.max(0.25, Math.min(0.95, 0.45 + scale * 0.4));

          return (
            <div
              key={`${w.text}-${i}`}
              className="absolute transform-gpu transition-all pointer-events-auto cursor-default will-change-transform"
              style={{
                transform: `translate3d(${w.x}px, ${w.y}px, ${w.z}px) rotateX(${w.rotX}deg) rotateY(${w.rotY}deg) rotateZ(${w.rotZ}deg) scale(${scale})`,
                filter: depthBlur > 0.4 ? `blur(${depthBlur.toFixed(1)}px)` : 'none',
                opacity,
                zIndex: Math.floor(scale * 100),
              }}
            >
              <div
                className="group relative flex items-center gap-1.5 px-3 py-1.5 rounded-2xl border backdrop-blur-md shadow-lg transition-transform duration-300 hover:scale-110"
                style={{
                  background: 'rgba(10, 15, 36, 0.65)',
                  borderColor: 'rgba(255, 255, 255, 0.15)',
                  boxShadow: `0 8px 32px -4px ${w.glow}`,
                }}
              >
                {/* Micro glowing node */}
                <span
                  className="h-1.5 w-1.5 rounded-full"
                  style={{
                    backgroundColor: w.glow,
                    boxShadow: `0 0 8px ${w.glow}`,
                  }}
                />
                <span
                  className={`bg-gradient-to-r ${w.color} bg-clip-text text-transparent font-extrabold text-sm sm:text-base tracking-wide`}
                >
                  {w.text}
                </span>
                <span className="text-[9px] uppercase tracking-wider text-neutral-400 font-mono opacity-60">
                  {w.lang}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
