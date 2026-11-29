import { useState } from 'react';
import {
  Check,
  Copy,
  Download,
  RotateCcw,
  Volume2,
  Square,
  Share2,
} from 'lucide-react';
import { translationApi } from '../api/translation';

interface OutputActionsProps {
  text: string;
  language: string;
  onRegenerate?: () => void;
  downloadFilename?: string;
}

export function OutputActions({
  text,
  language,
  onRegenerate,
  downloadFilename = 'anbu-tamil-translation.txt',
}: OutputActionsProps) {
  const [copied, setCopied] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [audioElem, setAudioElem] = useState<HTMLAudioElement | null>(null);

  if (!text || text.trim().length === 0) return null;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // fallback
    }
  };

  const handleListen = () => {
    if (speaking) {
      if (audioElem) {
        audioElem.pause();
        audioElem.currentTime = 0;
      }
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
      setSpeaking(false);
      return;
    }

    // Try high-fidelity backend TamilVision TTS first
    try {
      const audioUrl = translationApi.getTTSAudioUrl(text, language);
      const audio = new Audio(audioUrl);
      setAudioElem(audio);
      setSpeaking(true);

      audio.onended = () => setSpeaking(false);
      audio.onerror = () => {
        // Fallback to browser Web Speech API
        if ('speechSynthesis' in window) {
          window.speechSynthesis.cancel();
          const utter = new SpeechSynthesisUtterance(text);
          utter.lang = language === 'ta' ? 'ta-IN' : language;
          utter.onend = () => setSpeaking(false);
          utter.onerror = () => setSpeaking(false);
          window.speechSynthesis.speak(utter);
        } else {
          setSpeaking(false);
        }
      };

      audio.play().catch(() => {
        // Browser autoplay or network fallback to Web Speech
        if ('speechSynthesis' in window) {
          window.speechSynthesis.cancel();
          const utter = new SpeechSynthesisUtterance(text);
          utter.lang = language === 'ta' ? 'ta-IN' : language;
          utter.onend = () => setSpeaking(false);
          utter.onerror = () => setSpeaking(false);
          window.speechSynthesis.speak(utter);
        } else {
          setSpeaking(false);
        }
      });
    } catch {
      setSpeaking(false);
    }
  };

  const handleDownload = () => {
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = downloadFilename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: 'Anbu Tamil Translation',
          text,
        });
      } catch {
        // dismissed
      }
    } else {
      await handleCopy();
    }
  };

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--mist)] pt-3 text-xs">
      <div className="flex items-center gap-1">
        {/* Copy Button */}
        <button
          type="button"
          onClick={handleCopy}
          aria-label={copied ? 'Copied to clipboard' : 'Copy translation'}
          className="flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--mist)]/20 transition-colors"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-[var(--ink)]" /> : <Copy className="h-3.5 w-3.5" />}
          <span>{copied ? 'Copied' : 'Copy'}</span>
        </button>

        {/* Listen / TTS Button */}
        <button
          type="button"
          onClick={handleListen}
          aria-label={speaking ? 'Stop speech playback' : 'Listen to speech playback'}
          className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold transition-all ${
            speaking
              ? 'bg-[var(--ink)] text-[var(--bg)] shadow-xs'
              : 'text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--surface-raised)]'
          }`}
        >
          {speaking ? (
            <>
              <Square className="h-3.5 w-3.5" />
              <span>Stop</span>
              <div className="ml-1 flex items-center gap-0.5" aria-hidden="true">
                <span className="h-2 w-0.5 animate-pulse bg-[var(--bg)]" />
                <span className="h-3.5 w-0.5 animate-pulse bg-[var(--bg)] [animation-delay:150ms]" />
                <span className="h-2.5 w-0.5 animate-pulse bg-[var(--bg)] [animation-delay:300ms]" />
                <span className="h-1.5 w-0.5 animate-pulse bg-[var(--bg)] [animation-delay:75ms]" />
              </div>
            </>
          ) : (
            <>
              <Volume2 className="h-3.5 w-3.5" />
              <span>Listen</span>
            </>
          )}
        </button>

        {/* Download Button */}
        <button
          type="button"
          onClick={handleDownload}
          aria-label="Download translation as text"
          className="flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--mist)]/20 transition-colors"
        >
          <Download className="h-3.5 w-3.5" />
          <span>Export</span>
        </button>

        {/* Share Button */}
        <button
          type="button"
          onClick={handleShare}
          aria-label="Share translation"
          className="hidden sm:flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--mist)]/20 transition-colors"
        >
          <Share2 className="h-3.5 w-3.5" />
          <span>Share</span>
        </button>
      </div>

      {/* Optional Regenerate Action */}
      {onRegenerate && (
        <button
          type="button"
          onClick={onRegenerate}
          aria-label="Re-translate content"
          className="flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold text-[var(--steel)] hover:text-[var(--ink)] hover:bg-[var(--mist)]/20 transition-colors"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>Retry</span>
        </button>
      )}
    </div>
  );
}
