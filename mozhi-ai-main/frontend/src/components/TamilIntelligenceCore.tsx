import { useEffect, useRef, useState } from 'react';
import { Brain, Cpu, BookOpen, Layers } from 'lucide-react';

// Classical & Modern Tamil Alphabets (Uyir, Mei, Ayutham, Grantha)
const TAMIL_GLYPHS = [
  'அ', 'ஆ', 'இ', 'ஈ', 'உ', 'ஊ', 'எ', 'ஏ', 'ஐ', 'ஒ', 'ஓ', 'ஔ', 'ஃ',
  'க்', 'ங்', 'ச்', 'ஞ்', 'ட்', 'ண்', 'த்', 'ந்', 'ப்', 'ம்', 'ய்', 'ர்',
  'ல்', 'வ்', 'ழ்', 'ள்', 'ற்', 'ன்', 'ஸ', 'ஷ', 'ஜ', 'ஹ', 'க்ஷ', 'ஸ்ரீ'
];

interface Point3D {
  x: number;
  y: number;
  z: number;
  char: string;
  origX: number;
  origY: number;
  origZ: number;
}

export function TamilIntelligenceCore() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [activeMetric, setActiveMetric] = useState<string>('Thirukkural Engine');
  const isDraggingRef = useRef(false);
  const dragStartRef = useRef({ x: 0, y: 0 });
  const rotRef = useRef({ x: 0.35, y: 0.5 });
  const rotVelRef = useRef({ x: 0.003, y: 0.007 });
  const isVisibleRef = useRef(true);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Detect mobile
    const isMobile = window.innerWidth < 768;
    const radius = isMobile ? 120 : 160;

    // Distribute points on sphere using Golden Spiral / Fibonacci lattice
    const glyphs = TAMIL_GLYPHS;
    const points: Point3D[] = [];
    const phi = Math.PI * (3 - Math.sqrt(5)); // Golden angle

    for (let i = 0; i < glyphs.length; i++) {
      const y = 1 - (i / (glyphs.length - 1)) * 2; // y from 1 to -1
      const radiusAtY = Math.sqrt(1 - y * y);
      const theta = phi * i;

      const x = Math.cos(theta) * radiusAtY;
      const z = Math.sin(theta) * radiusAtY;

      points.push({
        char: glyphs[i],
        x: x * radius,
        y: y * radius,
        z: z * radius,
        origX: x * radius,
        origY: y * radius,
        origZ: z * radius,
      });
    }

    // Set canvas dimensions
    const resize = () => {
      if (!canvas || !containerRef.current) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const width = containerRef.current.clientWidth;
      const height = containerRef.current.clientHeight;
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.scale(dpr, dpr);
    };
    resize();
    window.addEventListener('resize', resize, { passive: true });

    // Intersection observer
    const observer = new IntersectionObserver(([entry]) => {
      isVisibleRef.current = entry.isIntersecting;
    }, { threshold: 0.05 });
    observer.observe(containerRef.current!);

    // Drag handlers
    const onMouseDown = (e: MouseEvent) => {
      isDraggingRef.current = true;
      dragStartRef.current = { x: e.clientX, y: e.clientY };
    };
    const onMouseMove = (e: MouseEvent) => {
      if (!isDraggingRef.current) return;
      const dx = e.clientX - dragStartRef.current.x;
      const dy = e.clientY - dragStartRef.current.y;
      dragStartRef.current = { x: e.clientX, y: e.clientY };
      rotRef.current.y += dx * 0.008;
      rotRef.current.x += dy * 0.008;
    };
    const onMouseUp = () => {
      isDraggingRef.current = false;
    };

    const cEl = canvas;
    cEl.addEventListener('mousedown', onMouseDown);
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);

    // Touch support for mobile
    const onTouchStart = (e: TouchEvent) => {
      if (e.touches[0]) {
        isDraggingRef.current = true;
        dragStartRef.current = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      }
    };
    const onTouchMove = (e: TouchEvent) => {
      if (!isDraggingRef.current || !e.touches[0]) return;
      const dx = e.touches[0].clientX - dragStartRef.current.x;
      const dy = e.touches[0].clientY - dragStartRef.current.y;
      dragStartRef.current = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      rotRef.current.y += dx * 0.01;
      rotRef.current.x += dy * 0.01;
    };
    const onTouchEnd = () => {
      isDraggingRef.current = false;
    };
    cEl.addEventListener('touchstart', onTouchStart, { passive: true });
    window.addEventListener('touchmove', onTouchMove, { passive: true });
    window.addEventListener('touchend', onTouchEnd);

    let animationId: number;
    let pulseTime = 0;

    const render = () => {
      if (isVisibleRef.current) {
        pulseTime += 0.03;
        if (!isDraggingRef.current) {
          rotRef.current.x += rotVelRef.current.x;
          rotRef.current.y += rotVelRef.current.y;
        }

        const width = containerRef.current?.clientWidth || 360;
        const height = containerRef.current?.clientHeight || 360;
        const cx = width / 2;
        const cy = height / 2;

        ctx.clearRect(0, 0, width, height);

        // 1. Central Pulsing Holographic Core (Radial Gradient)
        const coreRadius = (35 + Math.sin(pulseTime * 1.5) * 8) * (isMobile ? 0.8 : 1);
        const coreGrad = ctx.createRadialGradient(cx, cy, 2, cx, cy, coreRadius * 2.2);
        coreGrad.addColorStop(0, 'rgba(251, 191, 36, 0.9)'); // Gold
        coreGrad.addColorStop(0.35, 'rgba(139, 92, 246, 0.55)'); // Violet
        coreGrad.addColorStop(0.7, 'rgba(6, 182, 212, 0.25)'); // Cyan
        coreGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');

        ctx.beginPath();
        ctx.arc(cx, cy, coreRadius * 2.2, 0, Math.PI * 2);
        ctx.fillStyle = coreGrad;
        ctx.fill();

        // 2. Gimbal Orbital Rings
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(rotRef.current.y * 0.6);
        ctx.scale(1, 0.35);
        ctx.beginPath();
        ctx.arc(0, 0, radius * 1.25, 0, Math.PI * 2);
        ctx.strokeStyle = 'rgba(245, 158, 11, 0.35)'; // Amber gold ring
        ctx.lineWidth = 1.5;
        ctx.setLineDash([8, 6]);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(-rotRef.current.x * 0.8 + 0.8);
        ctx.scale(0.38, 1);
        ctx.beginPath();
        ctx.arc(0, 0, radius * 1.35, 0, Math.PI * 2);
        ctx.strokeStyle = 'rgba(6, 182, 212, 0.35)'; // Cyan ring
        ctx.lineWidth = 1.5;
        ctx.setLineDash([12, 8]);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        // 3. 3D Rotation Matrices for Points
        const cosX = Math.cos(rotRef.current.x);
        const sinX = Math.sin(rotRef.current.x);
        const cosY = Math.cos(rotRef.current.y);
        const sinY = Math.sin(rotRef.current.y);

        const projected: { x: number; y: number; z: number; scale: number; char: string; alpha: number }[] = [];

        for (const pt of points) {
          // Rotate around Y
          let x1 = pt.origX * cosY - pt.origZ * sinY;
          let z1 = pt.origZ * cosY + pt.origX * sinY;

          // Rotate around X
          let y1 = pt.origY * cosX - z1 * sinX;
          let z2 = z1 * cosX + pt.origY * sinX;

          const fov = 450;
          const scale = fov / (fov + z2);
          const px = cx + x1 * scale;
          const py = cy + y1 * scale;
          const alpha = (z2 + radius) / (2 * radius); // 0 (far) to 1 (near)

          projected.push({
            x: px,
            y: py,
            z: z2,
            scale,
            char: pt.char,
            alpha: Math.max(0.18, Math.min(1.0, alpha)),
          });
        }

        // Sort by Z for proper depth rendering
        projected.sort((a, b) => a.z - b.z);

        // 4. Draw Synaptic Neural Connections between adjacent points
        const maxDist = isMobile ? 65 : 85;
        for (let i = 0; i < projected.length; i++) {
          for (let j = i + 1; j < projected.length; j++) {
            const p1 = projected[i];
            const p2 = projected[j];
            const dx = p1.x - p2.x;
            const dy = p1.y - p2.y;
            const dist = Math.sqrt(dx * dx + dy * dy);

            if (dist < maxDist) {
              const lineAlpha = (1 - dist / maxDist) * Math.min(p1.alpha, p2.alpha) * 0.45;
              ctx.beginPath();
              ctx.moveTo(p1.x, p1.y);
              ctx.lineTo(p2.x, p2.y);
              ctx.strokeStyle = `rgba(139, 92, 246, ${lineAlpha.toFixed(2)})`;
              ctx.lineWidth = 1;
              ctx.stroke();
            }
          }
        }

        // 5. Draw Glowing Tamil Characters
        ctx.font = `bold 16px "Noto Sans Tamil", sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        for (const pt of projected) {
          const fontSize = Math.floor(13 * pt.scale);
          ctx.font = `bold ${fontSize}px "Noto Sans Tamil", sans-serif`;

          // Golden glow for closer nodes, purple-cyan for distant nodes
          const isNear = pt.z > 0;
          if (isNear) {
            ctx.shadowColor = 'rgba(245, 158, 11, 0.85)';
            ctx.shadowBlur = 8 * pt.scale;
            ctx.fillStyle = `rgba(254, 240, 138, ${pt.alpha})`;
          } else {
            ctx.shadowColor = 'rgba(139, 92, 246, 0.5)';
            ctx.shadowBlur = 4 * pt.scale;
            ctx.fillStyle = `rgba(196, 181, 253, ${pt.alpha * 0.7})`;
          }

          ctx.fillText(pt.char, pt.x, pt.y);
          ctx.shadowBlur = 0;
        }
      }

      animationId = requestAnimationFrame(render);
    };

    animationId = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(animationId);
      window.removeEventListener('resize', resize);
      cEl.removeEventListener('mousedown', onMouseDown);
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
      cEl.removeEventListener('touchstart', onTouchStart);
      window.removeEventListener('touchmove', onTouchMove);
      window.removeEventListener('touchend', onTouchEnd);
      observer.disconnect();
    };
  }, []);

  return (
    <div className="relative flex flex-col items-center justify-center p-4 sm:p-6 rounded-3xl border border-amber-500/30 bg-gradient-to-b from-[#0a0f24]/90 via-[#0d1433]/90 to-[#070b1a]/95 backdrop-blur-xl shadow-[0_16px_50px_-10px_rgba(245,158,11,0.25)] overflow-hidden">
      {/* Ambient Lighting Orbs */}
      <div className="absolute top-0 right-1/4 w-48 h-48 bg-amber-500/15 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-0 left-1/4 w-48 h-48 bg-violet-600/20 rounded-full blur-3xl pointer-events-none" />

      {/* Header Pill */}
      <div className="relative z-10 flex items-center justify-center px-4 py-1.5 rounded-full border border-amber-500/40 bg-amber-500/10 mb-3 shadow-[0_0_15px_rgba(245,158,11,0.2)]">
        <span className="text-xs sm:text-[13px] font-bold text-amber-300 text-center tracking-wide">
          தமிழ் மொழி மையம்
        </span>
      </div>

      <p className="relative z-10 text-xs text-neutral-300 text-center max-w-md mb-2">
        Classical Sangam linguistics &amp; global language connections. Drag or tilt to rotate the 3D linguistic sphere.
      </p>

      {/* Interactive 3D Canvas */}
      <div
        ref={containerRef}
        className="relative w-full h-[280px] sm:h-[320px] md:h-[340px] cursor-grab active:cursor-grabbing flex items-center justify-center"
      >
        <canvas ref={canvasRef} className="w-full h-full block" />
      </div>

      {/* Core Telemetry Micro-Pills */}
      <div className="relative z-10 grid grid-cols-2 sm:grid-cols-4 gap-2 w-full mt-3">
        <button
          type="button"
          onClick={() => setActiveMetric('Thirukkural Engine')}
          className={`flex items-center gap-2 p-2.5 rounded-xl border text-left transition-all ${
            activeMetric === 'Thirukkural Engine'
              ? 'border-amber-400 bg-amber-500/20 shadow-[0_0_12px_rgba(245,158,11,0.3)]'
              : 'border-white/10 bg-white/5 hover:bg-white/10'
          }`}
        >
          <BookOpen className="w-4 h-4 text-amber-400 shrink-0" />
          <div>
            <div className="text-[11px] font-bold text-white leading-tight">1,330 Kurals</div>
            <div className="text-[9px] text-neutral-400">Classical DB</div>
          </div>
        </button>

        <button
          type="button"
          onClick={() => setActiveMetric('HWCR ResNet')}
          className={`flex items-center gap-2 p-2.5 rounded-xl border text-left transition-all ${
            activeMetric === 'HWCR ResNet'
              ? 'border-violet-400 bg-violet-500/20 shadow-[0_0_12px_rgba(139,92,246,0.3)]'
              : 'border-white/10 bg-white/5 hover:bg-white/10'
          }`}
        >
          <Brain className="w-4 h-4 text-violet-400 shrink-0" />
          <div>
            <div className="text-[11px] font-bold text-white leading-tight">156-Class</div>
            <div className="text-[9px] text-neutral-400">ResNet-18 HWCR</div>
          </div>
        </button>

        <button
          type="button"
          onClick={() => setActiveMetric('Multilingual Hub')}
          className={`flex items-center gap-2 p-2.5 rounded-xl border text-left transition-all ${
            activeMetric === 'Multilingual Hub'
              ? 'border-cyan-400 bg-cyan-500/20 shadow-[0_0_12px_rgba(6,182,212,0.3)]'
              : 'border-white/10 bg-white/5 hover:bg-white/10'
          }`}
        >
          <Cpu className="w-4 h-4 text-cyan-400 shrink-0" />
          <div>
            <div className="text-[11px] font-bold text-white leading-tight">150+ Dialects</div>
            <div className="text-[9px] text-neutral-400">Universal Hub</div>
          </div>
        </button>

        <button
          type="button"
          onClick={() => setActiveMetric('CRNN Document OCR')}
          className={`flex items-center gap-2 p-2.5 rounded-xl border text-left transition-all ${
            activeMetric === 'CRNN Document OCR'
              ? 'border-emerald-400 bg-emerald-500/20 shadow-[0_0_12px_rgba(16,185,129,0.3)]'
              : 'border-white/10 bg-white/5 hover:bg-white/10'
          }`}
        >
          <Layers className="w-4 h-4 text-emerald-400 shrink-0" />
          <div>
            <div className="text-[11px] font-bold text-white leading-tight">Optical OCR</div>
            <div className="text-[9px] text-neutral-400">Printed &amp; Palm</div>
          </div>
        </button>
      </div>
    </div>
  );
}
