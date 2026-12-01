import { useState, useEffect, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Search,
  Shuffle,
  Volume2,
  Copy,
  Check,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  Scroll,
  Quote,
} from 'lucide-react';

interface KuralItem {
  Number: number;
  Line1: string;
  Line2: string;
  Translation: string;
  mv?: string;
  sp?: string;
  mk?: string;
  explanation: string;
  couplet: string;
  transliteration1?: string;
  transliteration2?: string;
}

export function ThirukkuralExperience() {
  const [kurals, setKurals] = useState<KuralItem[]>([]);
  const [currentNumber, setCurrentNumber] = useState<number>(1);
  const [searchQuery, setSearchQuery] = useState('');
  const [commentaryTab, setCommentaryTab] = useState<'mv' | 'sp' | 'mk' | 'pope'>('mv');
  const [isCopied, setIsCopied] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  // Load kurals from public data
  useEffect(() => {
    fetch('/data/thirukkural.json')
      .then((res) => res.json())
      .then((data) => {
        if (data && data.kural) {
          setKurals(data.kural);
        }
      })
      .catch((err) => {
        console.error('Failed to load Thirukkural database:', err);
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, []);

  // Filtered kurals for search
  const filteredKurals = useMemo(() => {
    if (!searchQuery.trim()) return [];
    const q = searchQuery.toLowerCase().trim();
    return kurals
      .filter(
        (k) =>
          k.Number.toString() === q ||
          k.Line1.toLowerCase().includes(q) ||
          k.Line2.toLowerCase().includes(q) ||
          k.Translation.toLowerCase().includes(q) ||
          (k.transliteration1 && k.transliteration1.toLowerCase().includes(q))
      )
      .slice(0, 10);
  }, [kurals, searchQuery]);

  const activeKural = kurals.find((k) => k.Number === currentNumber) || kurals[0];

  const handleNext = () => {
    setCurrentNumber((prev) => (prev >= 1330 ? 1 : prev + 1));
  };

  const handlePrev = () => {
    setCurrentNumber((prev) => (prev <= 1 ? 1330 : prev - 1));
  };

  const handleRandom = () => {
    const randomNo = Math.floor(Math.random() * 1330) + 1;
    setCurrentNumber(randomNo);
    setSearchQuery('');
  };

  const handleCopy = async () => {
    if (!activeKural) return;
    const textToCopy = `திருக்குறள் #${activeKural.Number}\n${activeKural.Line1}\n${activeKural.Line2}\n\nTranslation: ${activeKural.Translation}\n— Anbu Tamil (அன்பு தமிழ்) · TamilVision`;
    try {
      await navigator.clipboard.writeText(textToCopy);
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  const handleSpeak = () => {
    if (!activeKural || typeof window === 'undefined' || !window.speechSynthesis) return;

    window.speechSynthesis.cancel();
    const textToSpeak = `${activeKural.Line1} ... ${activeKural.Line2}`;
    const utterance = new SpeechSynthesisUtterance(textToSpeak);
    utterance.lang = 'ta-IN';
    utterance.rate = 0.85;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
  };

  // Section and chapter computation
  const getPaalName = (no: number) => {
    if (no <= 380) return { ta: 'அறத்துப்பால்', en: 'Virtue (Aram)' };
    if (no <= 1080) return { ta: 'பொருட்பால்', en: 'Wealth & Polity (Porul)' };
    return { ta: 'காமத்துப்பால் / இன்பத்துப்பால்', en: 'Love (Inbam)' };
  };

  const paal = getPaalName(activeKural?.Number || 1);

  if (isLoading) {
    return (
      <div className="flex h-64 items-center justify-center rounded-3xl border border-amber-500/20 bg-[#080d22]/80 backdrop-blur-xl">
        <div className="flex items-center gap-3 text-amber-400">
          <Sparkles className="h-5 w-5 animate-spin" />
          <span className="font-serif text-sm tracking-widest">
            Loading Thirukkural Sanctorum (1,330 Couplets)...
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="relative rounded-3xl border border-amber-500/35 bg-gradient-to-br from-[#0c0f24]/95 via-[#131738]/95 to-[#090b1c]/95 p-5 sm:p-8 backdrop-blur-2xl shadow-[0_20px_60px_-15px_rgba(245,158,11,0.22)] overflow-hidden">
      {/* Palm-Leaf Parchment & Classical Inscription Texture Overlay */}
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.035] bg-repeat"
        style={{
          backgroundImage: `radial-gradient(circle at 50% 50%, #f59e0b 1px, transparent 1px)`,
          backgroundSize: '24px 24px',
        }}
      />
      <div className="pointer-events-none absolute -top-24 -left-24 w-80 h-80 bg-amber-500/10 rounded-full blur-[100px]" />
      <div className="pointer-events-none absolute -bottom-24 -right-24 w-80 h-80 bg-violet-600/15 rounded-full blur-[100px]" />

      {/* Top Header Bar */}
      <div className="relative z-10 flex flex-wrap items-center justify-between gap-4 border-b border-amber-500/20 pb-5">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-amber-500/40 bg-gradient-to-tr from-amber-500/20 to-orange-500/10 shadow-[0_0_20px_rgba(245,158,11,0.3)]">
            <Scroll className="h-5 w-5 text-amber-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-serif text-base sm:text-lg font-bold tracking-tight text-white">
                Thirukkural Literary Sanctorum (திருக்குறள் களஞ்சியம்)
              </h2>
              <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold text-amber-300">
                1,330 Couplets
              </span>
            </div>
            <p className="text-xs text-amber-200/60 font-sans">
              Universal classical ethics &amp; timeless philosophical wisdom by Thiruvalluvar.
            </p>
          </div>
        </div>

        {/* Action Controls: Random, TTS, Copy */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleRandom}
            title="Discover random couplet"
            className="flex items-center gap-1.5 rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 transition-all cursor-pointer shadow-xs"
          >
            <Shuffle className="h-3.5 w-3.5" />
            <span>Random Wisdom</span>
          </button>

          <button
            type="button"
            onClick={handleSpeak}
            title="Listen to Tamil pronunciation"
            className={`flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-all cursor-pointer shadow-xs ${
              isSpeaking
                ? 'border-emerald-400 bg-emerald-500/20 text-emerald-300 animate-pulse'
                : 'border-white/10 bg-white/5 text-neutral-300 hover:bg-white/10'
            }`}
          >
            <Volume2 className="h-3.5 w-3.5" />
            <span>{isSpeaking ? 'Reciting...' : 'Recite'}</span>
          </button>

          <button
            type="button"
            onClick={handleCopy}
            title="Copy couplet & translation"
            className="flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-neutral-300 hover:bg-white/10 transition-all cursor-pointer shadow-xs"
          >
            {isCopied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
            <span>{isCopied ? 'Copied' : 'Copy'}</span>
          </button>
        </div>
      </div>

      {/* Navigation & Search Row */}
      <div className="relative z-10 flex flex-wrap items-center justify-between gap-3 mt-4">
        {/* Navigation Step Arrows */}
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={handlePrev}
            className="flex h-8 w-8 items-center justify-center rounded-lg border border-amber-500/20 bg-amber-500/5 text-amber-300 hover:bg-amber-500/20 transition-colors"
            title="Previous Couplet"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>

          <div className="flex items-center gap-2 px-3 py-1 rounded-xl border border-amber-500/30 bg-amber-500/10">
            <span className="text-[11px] font-mono text-amber-400 uppercase tracking-widest font-bold">
              KURAL #{activeKural.Number}
            </span>
          </div>

          <button
            type="button"
            onClick={handleNext}
            className="flex h-8 w-8 items-center justify-center rounded-lg border border-amber-500/20 bg-amber-500/5 text-amber-300 hover:bg-amber-500/20 transition-colors"
            title="Next Couplet"
          >
            <ChevronRight className="h-4 w-4" />
          </button>

          {/* Paal classification */}
          <span className="hidden sm:inline-block text-xs font-semibold text-neutral-300 ml-2">
            {paal.ta} · <span className="text-neutral-400">{paal.en}</span>
          </span>
        </div>

        {/* Live Search Input */}
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-neutral-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search #1-1330 or Tamil/English word..."
            className="w-full pl-9 pr-3 py-1.5 rounded-xl border border-white/15 bg-white/5 text-xs text-white placeholder:text-neutral-500 outline-none focus:border-amber-400 transition-colors"
          />

          {/* Instant Search Dropdown */}
          {filteredKurals.length > 0 && (
            <div className="absolute top-full mt-2 left-0 right-0 z-30 max-h-56 overflow-y-auto rounded-2xl border border-amber-500/30 bg-[#0d122e]/95 p-1.5 shadow-2xl backdrop-blur-xl">
              {filteredKurals.map((k) => (
                <button
                  key={k.Number}
                  type="button"
                  onClick={() => {
                    setCurrentNumber(k.Number);
                    setSearchQuery('');
                  }}
                  className="w-full text-left p-2 rounded-xl hover:bg-amber-500/15 transition-colors cursor-pointer"
                >
                  <div className="flex items-center justify-between text-[11px] font-bold text-amber-300">
                    <span>குறள் #{k.Number}</span>
                    <span className="text-[10px] text-neutral-400 truncate max-w-[140px]">{k.Translation}</span>
                  </div>
                  <div className="text-xs text-neutral-200 truncate mt-0.5 font-['Noto_Sans_Tamil']">
                    {k.Line1}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Main Classical Inscription Card */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeKural.Number}
          initial={{ opacity: 0, y: 12, filter: 'blur(6px)' }}
          animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
          exit={{ opacity: 0, y: -12, filter: 'blur(6px)' }}
          transition={{ duration: 0.35, ease: 'easeOut' }}
          className="relative mt-6 rounded-2xl border border-amber-500/30 bg-gradient-to-b from-[#181d3f]/70 via-[#101435]/80 to-[#0c0f29]/90 p-6 sm:p-8 shadow-inner"
        >
          {/* Decorative Corner Filigrees */}
          <span className="absolute top-3 left-3 text-amber-500/40 text-xs font-serif select-none">❖</span>
          <span className="absolute top-3 right-3 text-amber-500/40 text-xs font-serif select-none">❖</span>
          <span className="absolute bottom-3 left-3 text-amber-500/40 text-xs font-serif select-none">❖</span>
          <span className="absolute bottom-3 right-3 text-amber-500/40 text-xs font-serif select-none">❖</span>

          {/* Sacred Couplet Lines */}
          <div className="text-center my-3 space-y-2">
            <h3 className="font-['Noto_Sans_Tamil'] text-xl sm:text-2xl md:text-3xl font-extrabold tracking-wide leading-relaxed bg-gradient-to-r from-amber-200 via-amber-300 to-yellow-100 bg-clip-text text-transparent drop-shadow-[0_2px_12px_rgba(245,158,11,0.35)]">
              {activeKural.Line1}
            </h3>
            <h3 className="font-['Noto_Sans_Tamil'] text-xl sm:text-2xl md:text-3xl font-extrabold tracking-wide leading-relaxed bg-gradient-to-r from-amber-200 via-amber-300 to-yellow-100 bg-clip-text text-transparent drop-shadow-[0_2px_12px_rgba(245,158,11,0.35)]">
              {activeKural.Line2}
            </h3>
          </div>

          {/* Transliteration */}
          {activeKural.transliteration1 && (
            <div className="text-center mt-3 text-xs sm:text-sm font-serif italic text-amber-300/70">
              {activeKural.transliteration1} · {activeKural.transliteration2}
            </div>
          )}

          {/* English Translation (Rev. Dr. G.U. Pope) */}
          <div className="mt-6 pt-5 border-t border-amber-500/20 text-center">
            <Quote className="h-4 w-4 text-amber-400/60 mx-auto mb-1.5" />
            <blockquote className="font-serif text-sm sm:text-base italic text-neutral-100 max-w-2xl mx-auto leading-relaxed">
              "{activeKural.Translation}"
            </blockquote>
            <p className="text-[11px] font-mono uppercase tracking-widest text-amber-400/70 mt-1">
              Rev. Dr. G.U. Pope Classical Metrical Translation
            </p>
          </div>
        </motion.div>
      </AnimatePresence>

      {/* Commentary & Meaning Tabs */}
      <div className="relative z-10 mt-6">
        <div className="flex flex-wrap items-center gap-1.5 border-b border-white/10 pb-2">
          <span className="text-[11px] font-bold uppercase tracking-wider text-neutral-400 mr-2">
            Commentary / உரை:
          </span>
          <button
            type="button"
            onClick={() => setCommentaryTab('mv')}
            className={`rounded-lg px-3 py-1 text-xs font-semibold transition-all ${
              commentaryTab === 'mv'
                ? 'bg-amber-500 text-black font-bold shadow-sm'
                : 'border border-white/10 text-neutral-300 hover:text-white'
            }`}
          >
            மு. வரதராசனார் (M.V.)
          </button>
          <button
            type="button"
            onClick={() => setCommentaryTab('sp')}
            className={`rounded-lg px-3 py-1 text-xs font-semibold transition-all ${
              commentaryTab === 'sp'
                ? 'bg-amber-500 text-black font-bold shadow-sm'
                : 'border border-white/10 text-neutral-300 hover:text-white'
            }`}
          >
            சாலமன் பாப்பையா (S.P.)
          </button>
          <button
            type="button"
            onClick={() => setCommentaryTab('mk')}
            className={`rounded-lg px-3 py-1 text-xs font-semibold transition-all ${
              commentaryTab === 'mk'
                ? 'bg-amber-500 text-black font-bold shadow-sm'
                : 'border border-white/10 text-neutral-300 hover:text-white'
            }`}
          >
            கலைஞர் மு. கருணாநிதி
          </button>
          <button
            type="button"
            onClick={() => setCommentaryTab('pope')}
            className={`rounded-lg px-3 py-1 text-xs font-semibold transition-all ${
              commentaryTab === 'pope'
                ? 'bg-amber-500 text-black font-bold shadow-sm'
                : 'border border-white/10 text-neutral-300 hover:text-white'
            }`}
          >
            English Exegesis
          </button>
        </div>

        {/* Selected Commentary Box */}
        <div className="mt-3 rounded-xl border border-white/10 bg-white/5 p-4 text-neutral-200">
          {commentaryTab === 'mv' && (
            <div>
              <span className="block text-[10px] font-bold uppercase tracking-wider text-amber-400 mb-1">
                மு. வரதராசனார் உரை:
              </span>
              <p className="font-['Noto_Sans_Tamil'] text-sm leading-relaxed">
                {activeKural.mv || 'உரை விவரங்கள் கிடைக்கவில்லை.'}
              </p>
            </div>
          )}

          {commentaryTab === 'sp' && (
            <div>
              <span className="block text-[10px] font-bold uppercase tracking-wider text-amber-400 mb-1">
                சாலமன் பாப்பையா உரை:
              </span>
              <p className="font-['Noto_Sans_Tamil'] text-sm leading-relaxed">
                {activeKural.sp || 'உரை விவரங்கள் கிடைக்கவில்லை.'}
              </p>
            </div>
          )}

          {commentaryTab === 'mk' && (
            <div>
              <span className="block text-[10px] font-bold uppercase tracking-wider text-amber-400 mb-1">
                கலைஞர் உரை:
              </span>
              <p className="font-['Noto_Sans_Tamil'] text-sm leading-relaxed">
                {activeKural.mk || 'உரை விவரங்கள் கிடைக்கவில்லை.'}
              </p>
            </div>
          )}

          {commentaryTab === 'pope' && (
            <div>
              <span className="block text-[10px] font-bold uppercase tracking-wider text-cyan-400 mb-1">
                Detailed English Philosophical Meaning:
              </span>
              <p className="font-serif text-sm leading-relaxed italic text-neutral-200">
                {activeKural.explanation || activeKural.couplet}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
