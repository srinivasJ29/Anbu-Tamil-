import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowRight, Sparkles, RefreshCw, Zap } from 'lucide-react';
import { translationApi } from '../api/translation';

interface TransformPair {
  source: string;
  sourceLang: string;
  target: string;
  targetLang: string;
  sourceScript: string;
  targetScript: string;
}

const DEFAULT_PAIRS: TransformPair[] = [
  { source: 'HELLO', sourceLang: 'English', sourceScript: 'en', target: 'வணக்கம்', targetLang: 'Tamil', targetScript: 'ta' },
  { source: 'LITERATURE', sourceLang: 'English', sourceScript: 'en', target: 'இலக்கியம்', targetLang: 'Tamil', targetScript: 'ta' },
  { source: 'LOVE & CARE', sourceLang: 'English', sourceScript: 'en', target: 'அன்பு & பாசம்', targetLang: 'Tamil', targetScript: 'ta' },
  { source: 'HARMONY', sourceLang: 'English', sourceScript: 'en', target: 'நல்லிணக்கம்', targetLang: 'Tamil', targetScript: 'ta' },
  { source: 'WISDOM', sourceLang: 'English', sourceScript: 'en', target: 'மெய்யறிவு', targetLang: 'Tamil', targetScript: 'ta' },
  { source: 'நமஸ்காரம்', sourceLang: 'Telugu', sourceScript: 'te', target: 'வணக்கம்', targetLang: 'Tamil', targetScript: 'ta' },
  { source: 'नमस्ते', sourceLang: 'Hindi', sourceScript: 'hi', target: 'வணக்கம்', targetLang: 'Tamil', targetScript: 'ta' },
];

export function LanguageTransformationEngine({
  customSource,
  customTarget,
  onTransformComplete,
}: {
  customSource?: string;
  customTarget?: string;
  onTransformComplete?: () => void;
}) {
  const [pairIndex, setPairIndex] = useState(0);
  const [phase, setPhase] = useState<'source' | 'dissolving' | 'pathway' | 'reforming' | 'completed'>('source');
  const [customInput, setCustomInput] = useState('');
  const [isTranslatingLive, setIsTranslatingLive] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const activePair = customSource && customTarget
    ? { source: customSource, sourceLang: 'Input', sourceScript: 'auto', target: customTarget, targetLang: 'Output', targetScript: 'ta' }
    : DEFAULT_PAIRS[pairIndex];

  // Particle simulation ref
  const particlesRef = useRef<Array<{
    x: number;
    y: number;
    targetX: number;
    targetY: number;
    vx: number;
    vy: number;
    size: number;
    color: string;
    alpha: number;
  }>>([]);

  // Transition controller
  useEffect(() => {
    let t1: NodeJS.Timeout;
    let t2: NodeJS.Timeout;
    let t3: NodeJS.Timeout;
    let t4: NodeJS.Timeout;

    // Reset to source
    setPhase('source');

    // 1. Hold source word for 1.6s
    t1 = setTimeout(() => {
      setPhase('dissolving');
      initParticles();

      // 2. Dissolve and transit through luminous pathway (0.9s)
      t2 = setTimeout(() => {
        setPhase('pathway');

        // 3. Reforming target word (0.8s)
        t3 = setTimeout(() => {
          setPhase('reforming');

          // 4. Completed hold (2.5s)
          t4 = setTimeout(() => {
            setPhase('completed');
            onTransformComplete?.();
            if (!customSource) {
              setPairIndex((prev) => (prev + 1) % DEFAULT_PAIRS.length);
            }
          }, 2400);
        }, 800);
      }, 900);
    }, 1800);

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      clearTimeout(t4);
    };
  }, [pairIndex, customSource, customTarget]);

  // Initialize particle cloud
  const initParticles = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const width = canvas.width;
    const height = canvas.height;
    const count = 90;

    const colors = ['#f59e0b', '#8b5cf6', '#06b6d4', '#ec4899', '#10b981', '#fbbf24'];
    const newParticles = [];

    const startX = width * 0.28;
    const endX = width * 0.72;
    const midY = height * 0.5;

    for (let i = 0; i < count; i++) {
      const angle = (Math.PI * 2 * i) / count;
      const speed = Math.random() * 2.5 + 1.5;
      newParticles.push({
        x: startX + (Math.random() - 0.5) * 80,
        y: midY + (Math.random() - 0.5) * 50,
        targetX: endX + (Math.random() - 0.5) * 80,
        targetY: midY + (Math.random() - 0.5) * 50,
        vx: Math.cos(angle) * speed + 2.5,
        vy: Math.sin(angle) * speed,
        size: Math.random() * 2.8 + 1.2,
        color: colors[Math.floor(Math.random() * colors.length)],
        alpha: Math.random() * 0.7 + 0.3,
      });
    }

    particlesRef.current = newParticles;
  };

  // Canvas particle stream render
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      if (phase === 'dissolving' || phase === 'pathway' || phase === 'reforming') {
        // Draw luminous energy conduit line
        const midY = canvas.height * 0.5;
        const grad = ctx.createLinearGradient(canvas.width * 0.2, midY, canvas.width * 0.8, midY);
        grad.addColorStop(0, 'rgba(245, 158, 11, 0.2)');
        grad.addColorStop(0.5, 'rgba(139, 92, 246, 0.45)');
        grad.addColorStop(1, 'rgba(6, 182, 212, 0.3)');

        ctx.beginPath();
        ctx.moveTo(canvas.width * 0.2, midY);
        ctx.bezierCurveTo(
          canvas.width * 0.4, midY - 25,
          canvas.width * 0.6, midY + 25,
          canvas.width * 0.8, midY
        );
        ctx.strokeStyle = grad;
        ctx.lineWidth = 3;
        ctx.stroke();

        // Update & draw particles
        for (const p of particlesRef.current) {
          if (phase === 'pathway') {
            p.x += (p.targetX - p.x) * 0.08 + p.vx * 0.4;
            p.y += (p.targetY - p.y) * 0.08 + p.vy * 0.3;
          } else if (phase === 'dissolving') {
            p.x += p.vx;
            p.y += p.vy;
          } else if (phase === 'reforming') {
            p.x += (p.targetX - p.x) * 0.2;
            p.y += (p.targetY - p.y) * 0.2;
          }

          ctx.beginPath();
          ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
          ctx.fillStyle = p.color;
          ctx.globalAlpha = p.alpha;
          ctx.shadowBlur = 8;
          ctx.shadowColor = p.color;
          ctx.fill();
          ctx.shadowBlur = 0;
        }
        ctx.globalAlpha = 1.0;
      }

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);

    return () => cancelAnimationFrame(animId);
  }, [phase]);

  // Handle custom instant translation test
  const handleLiveTranslateTest = async () => {
    if (!customInput.trim()) return;
    setIsTranslatingLive(true);
    try {
      const res = await translationApi.translateText({
        text: customInput.trim(),
        source_language: 'auto',
        target_language: 'ta',
        style: 'Natural',
      });
      // Replace with translated result
      DEFAULT_PAIRS.unshift({
        source: customInput.trim(),
        sourceLang: 'Input',
        sourceScript: 'auto',
        target: res.translated_content,
        targetLang: 'Tamil',
        targetScript: 'ta',
      });
      setPairIndex(0);
      setCustomInput('');
    } catch {
      // Handled silently
    } finally {
      setIsTranslatingLive(false);
    }
  };

  return (
    <div
      ref={containerRef}
      className="relative flex flex-col items-center justify-center p-6 rounded-3xl border border-violet-500/30 bg-gradient-to-br from-[#0c102c]/90 via-[#101438]/90 to-[#06091d]/95 backdrop-blur-xl shadow-[0_16px_50px_-10px_rgba(139,92,246,0.25)] overflow-hidden"
    >
      {/* Ambient background glows */}
      <div className="absolute top-1/2 left-1/4 -translate-y-1/2 w-64 h-64 bg-amber-500/15 rounded-full blur-[80px] pointer-events-none" />
      <div className="absolute top-1/2 right-1/4 -translate-y-1/2 w-64 h-64 bg-cyan-500/15 rounded-full blur-[80px] pointer-events-none" />

      {/* Header Badge */}
      <div className="relative z-10 flex items-center justify-between w-full mb-4">
        <div className="flex items-center gap-2 px-3 py-1 rounded-full border border-violet-500/40 bg-violet-500/10">
          <Zap className="w-3.5 h-3.5 text-violet-400" />
          <span className="text-[11px] font-extrabold uppercase tracking-widest text-violet-300">
            Language Transformation Engine
          </span>
        </div>

        <button
          type="button"
          onClick={() => setPairIndex((p) => (p + 1) % DEFAULT_PAIRS.length)}
          title="Next phrase"
          className="flex items-center gap-1 text-[11px] font-semibold text-neutral-400 hover:text-white px-2.5 py-1 rounded-lg border border-white/10 hover:border-white/20 transition-all cursor-pointer"
        >
          <RefreshCw className="w-3 h-3" />
          <span>Next Sample</span>
        </button>
      </div>

      {/* Central 3D Particle Transformation Canvas & Stage */}
      <div className="relative w-full h-[180px] sm:h-[210px] flex items-center justify-between px-4 sm:px-12 my-2">
        <canvas
          ref={canvasRef}
          width={680}
          height={210}
          className="absolute inset-0 w-full h-full pointer-events-none z-10"
        />

        {/* Left Side: Source Word */}
        <div className="relative z-20 flex flex-col items-center justify-center w-1/3 text-center">
          <span className="text-[10px] uppercase tracking-wider text-amber-400/80 font-mono mb-1">
            {activePair.sourceLang} Source
          </span>
          <AnimatePresence mode="wait">
            {phase === 'source' && (
              <motion.div
                key={`src-${activePair.source}`}
                initial={{ opacity: 0, scale: 0.8, rotateX: 30, z: -100 }}
                animate={{ opacity: 1, scale: 1, rotateX: 0, z: 0 }}
                exit={{ opacity: 0, scale: 1.15, filter: 'blur(8px)', rotateY: 25 }}
                transition={{ duration: 0.5, ease: 'easeOut' }}
                className="relative px-4 py-2.5 rounded-2xl border border-amber-500/40 bg-amber-500/10 backdrop-blur-md shadow-[0_0_25px_rgba(245,158,11,0.35)]"
              >
                <span className="text-xl sm:text-2xl md:text-3xl font-black bg-gradient-to-r from-amber-300 via-orange-400 to-amber-200 bg-clip-text text-transparent">
                  {activePair.source}
                </span>
              </motion.div>
            )}
            {phase !== 'source' && (
              <div className="h-12 flex items-center justify-center opacity-30">
                <span className="text-sm font-bold text-neutral-400 font-mono">
                  {phase === 'dissolving' ? 'Dissolving...' : 'Transiting...'}
                </span>
              </div>
            )}
          </AnimatePresence>
        </div>

        {/* Center: Luminous Particle Gateway Symbol */}
        <div className="relative z-20 flex flex-col items-center justify-center">
          <div className="h-10 w-10 rounded-full border border-violet-500/40 bg-violet-600/20 backdrop-blur-md flex items-center justify-center shadow-[0_0_20px_rgba(139,92,246,0.5)]">
            <ArrowRight className="w-5 h-5 text-violet-300 animate-pulse" />
          </div>
          <span className="text-[9px] uppercase font-mono tracking-widest text-violet-300/80 mt-1.5">
            {phase === 'pathway' ? 'Language Conduit' : 'Photonic Transit'}
          </span>
        </div>

        {/* Right Side: Reformed Target Word */}
        <div className="relative z-20 flex flex-col items-center justify-center w-1/3 text-center">
          <span className="text-[10px] uppercase tracking-wider text-cyan-400/80 font-mono mb-1">
            {activePair.targetLang} Target
          </span>
          <AnimatePresence mode="wait">
            {(phase === 'reforming' || phase === 'completed') && (
              <motion.div
                key={`tgt-${activePair.target}`}
                initial={{ opacity: 0, scale: 0.4, filter: 'blur(12px)', rotateY: -35 }}
                animate={{ opacity: 1, scale: 1, filter: 'blur(0px)', rotateY: 0 }}
                transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                className="relative px-4 py-2.5 rounded-2xl border border-cyan-400/50 bg-cyan-500/10 backdrop-blur-md shadow-[0_0_35px_rgba(6,182,212,0.45)]"
              >
                <span className="text-xl sm:text-2xl md:text-3xl font-black bg-gradient-to-r from-cyan-300 via-teal-300 to-emerald-300 bg-clip-text text-transparent font-['Noto_Sans_Tamil']">
                  {activePair.target}
                </span>
              </motion.div>
            )}
            {phase !== 'reforming' && phase !== 'completed' && (
              <div className="h-12 flex items-center justify-center opacity-30">
                <span className="text-sm font-bold text-neutral-400 font-mono">
                  Synthesizing...
                </span>
              </div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Interactive Custom Test Bar */}
      <div className="relative z-20 flex flex-wrap items-center gap-2 w-full mt-2 pt-3 border-t border-white/10">
        <input
          type="text"
          value={customInput}
          onChange={(e) => setCustomInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleLiveTranslateTest()}
          placeholder="Test transformation (e.g. Future, Peace, Technology)..."
          className="flex-1 bg-white/5 border border-white/15 rounded-xl px-3.5 py-1.5 text-xs text-white placeholder:text-neutral-500 outline-none focus:border-violet-400 transition-colors"
        />
        <button
          type="button"
          onClick={handleLiveTranslateTest}
          disabled={isTranslatingLive || !customInput.trim()}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-600 hover:from-violet-500 hover:to-cyan-500 text-white font-bold text-xs shadow-md transition-all disabled:opacity-50 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>{isTranslatingLive ? 'Transforming...' : 'Simulate'}</span>
        </button>
      </div>
    </div>
  );
}
