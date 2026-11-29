import { useState, useEffect } from 'react';
import { BookOpen, Search, X, Loader2, Sparkles } from 'lucide-react';

interface CoupletData {
  kural_no: number;
  line1: string;
  line2: string;
  full_tamil: string;
  english_translation: string;
  section: { tamil: string; english: string };
  chapter: { tamil: string; english: string };
  commentaries: {
    mu_varadarajan: string;
    solomon_pappaiah: string;
    kalaignar: string;
    general_explanation: string;
  };
  translator_attribution: string;
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function ThirukkuralExplorerModal({ isOpen, onClose }: Props) {
  const [searchTerm, setSearchTerm] = useState('அகர');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<CoupletData[]>([]);
  const [selectedKural, setSelectedKural] = useState<CoupletData | null>(null);
  const [activeCommentary, setActiveCommentary] = useState<'mv' | 'sp' | 'mk' | 'gen'>('mv');

  const performSearch = async (query: string) => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const isNum = !isNaN(Number(query.trim()));
      if (isNum && Number(query.trim()) >= 1 && Number(query.trim()) <= 1330) {
        const res = await fetch(`/api/v1/tamilvision/kural/${query.trim()}`);
        if (res.ok) {
          const item = await res.json();
          setResults([item]);
          setSelectedKural(item);
        }
      } else {
        const res = await fetch(`/api/v1/tamilvision/kural-search?q=${encodeURIComponent(query.trim())}&limit=8`);
        if (res.ok) {
          const data = await res.json();
          setResults(data.results || []);
          if (data.results && data.results.length > 0) {
            setSelectedKural(data.results[0]);
          }
        }
      }
    } catch (e) {
      console.error('Kural search failed:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      performSearch(searchTerm);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm">
      <div className="relative flex h-[90vh] max-h-[820px] w-full max-w-4xl flex-col rounded-3xl border border-[var(--border)] bg-[var(--surface)] shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[var(--border)] px-6 py-4 bg-[var(--surface)]">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-tr from-amber-500 to-amber-400 text-white shadow-md">
              <BookOpen className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[var(--text)]">திருக்குறள் பேரறிவகம் (Thirukkural Intelligence)</h2>
              <p className="text-xs text-[var(--text-secondary)]">All 1,330 couplets with G.U. Pope English translation and classical commentaries</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-xl border border-[var(--border)] p-2 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text)] transition"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Search Bar */}
        <div className="border-b border-[var(--border)] px-6 py-3 bg-[var(--bg)]/50">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              performSearch(searchTerm);
            }}
            className="flex items-center gap-2"
          >
            <div className="relative flex-1">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[var(--text-secondary)]" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search by Tamil word (e.g. அன்பு, கல்வி, அறம்) or Couplet Number (1 - 1330)..."
                className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface)] pl-10 pr-4 py-2 text-sm text-[var(--text)] placeholder-[var(--text-secondary)] focus:outline-none focus:border-[var(--primary)] shadow-sm"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="flex items-center gap-1.5 rounded-xl bg-[var(--primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90 transition disabled:opacity-50"
            >
              {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
              <span>Search</span>
            </button>
          </form>
        </div>

        {/* Content Body */}
        <div className="grid flex-1 grid-cols-1 md:grid-cols-12 overflow-hidden">
          {/* Results List */}
          <div className="md:col-span-4 border-r border-[var(--border)] overflow-y-auto p-3 space-y-2 bg-[var(--bg)]/30">
            {loading ? (
              <div className="flex flex-col items-center justify-center py-16 text-center text-xs text-[var(--text-secondary)]">
                <Loader2 className="h-6 w-6 animate-spin text-amber-500 mb-2" />
                <span>Searching classical corpus...</span>
              </div>
            ) : results.length === 0 ? (
              <div className="p-8 text-center text-xs text-[var(--text-secondary)]">
                No matching couplets found. Try another Tamil keyword or index (1-1330).
              </div>
            ) : (
              results.map((kural) => (
                <button
                  key={kural.kural_no}
                  onClick={() => setSelectedKural(kural)}
                  className={`w-full text-left rounded-2xl p-3 border transition ${
                    selectedKural?.kural_no === kural.kural_no
                      ? 'border-amber-500/50 bg-amber-500/10 shadow-sm'
                      : 'border-[var(--border)] bg-[var(--surface)] hover:border-amber-500/30'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="rounded-lg bg-amber-500/20 px-2 py-0.5 text-[11px] font-bold text-amber-600 dark:text-amber-400">
                      குறள் #{kural.kural_no}
                    </span>
                  </div>
                  <p className="line-clamp-2 text-xs font-medium text-[var(--text)] tamil-text leading-relaxed">
                    {kural.line1}
                  </p>
                  <p className="line-clamp-1 mt-1 text-[11px] text-[var(--text-secondary)] italic">
                    "{kural.english_translation}"
                  </p>
                </button>
              ))
            )}
          </div>

          {/* Couplet Details View */}
          <div className="md:col-span-8 overflow-y-auto p-6 space-y-5 bg-[var(--surface)]">
            {selectedKural ? (
              <>
                {/* Couplet Classical Card */}
                <div className="rounded-2xl border border-amber-500/30 bg-gradient-to-br from-amber-500/10 via-amber-500/5 to-transparent p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-3">
                    <span className="rounded-xl bg-amber-500 text-white px-3 py-1 text-xs font-bold shadow-sm">
                      குறள் {selectedKural.kural_no}
                    </span>
                    <span className="text-[11px] font-medium text-amber-600 dark:text-amber-400">
                      Rev. G. U. Pope English Translation (1886)
                    </span>
                  </div>

                  {/* Classical Verse Lines */}
                  <div className="space-y-1.5 mb-4 pl-3 border-l-4 border-amber-500">
                    <p className="text-base font-semibold text-[var(--text)] tamil-text leading-relaxed">
                      {selectedKural.line1}
                    </p>
                    <p className="text-base font-semibold text-[var(--text)] tamil-text leading-relaxed">
                      {selectedKural.line2}
                    </p>
                  </div>

                  {/* English Translation */}
                  <div className="rounded-xl bg-[var(--surface)]/80 p-3.5 border border-amber-500/20">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400 mb-1">
                      English Verse Translation
                    </div>
                    <p className="text-sm italic font-serif text-[var(--text)] leading-relaxed">
                      "{selectedKural.english_translation}"
                    </p>
                  </div>
                </div>

                {/* Commentaries Section */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                      Classical Commentaries (உரைகள்)
                    </h3>
                  </div>

                  {/* Tabs */}
                  <div className="flex flex-wrap gap-1.5 border-b border-[var(--border)] pb-2">
                    {[
                      { id: 'mv', label: 'மு. வரதராசன் உரை' },
                      { id: 'sp', label: 'சாலமன் பாப்பையா உரை' },
                      { id: 'mk', label: 'கலைஞர் உரை' },
                      { id: 'gen', label: 'General Explanation' }
                    ].map((tab) => (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => setActiveCommentary(tab.id as any)}
                        className={`rounded-xl px-3 py-1.5 text-xs font-medium transition ${
                          activeCommentary === tab.id
                            ? 'bg-amber-500 text-white shadow-sm'
                            : 'bg-[var(--bg)] text-[var(--text-secondary)] hover:text-[var(--text)]'
                        }`}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>

                  {/* Commentary Box */}
                  <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg)]/50 p-4 text-sm text-[var(--text)] tamil-text leading-relaxed min-h-[100px]">
                    {activeCommentary === 'mv' && (
                      <p>{selectedKural.commentaries.mu_varadarajan || 'உரை விவரம் கிடைக்கவில்லை.'}</p>
                    )}
                    {activeCommentary === 'sp' && (
                      <p>{selectedKural.commentaries.solomon_pappaiah || 'உரை விவரம் கிடைக்கவில்லை.'}</p>
                    )}
                    {activeCommentary === 'mk' && (
                      <p>{selectedKural.commentaries.kalaignar || 'உரை விவரம் கிடைக்கவில்லை.'}</p>
                    )}
                    {activeCommentary === 'gen' && (
                      <p className="font-serif italic">{selectedKural.commentaries.general_explanation || 'No general explanation recorded.'}</p>
                    )}
                  </div>
                </div>
              </>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-[var(--text-secondary)]">
                Select a couplet from the list to view classical details.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
