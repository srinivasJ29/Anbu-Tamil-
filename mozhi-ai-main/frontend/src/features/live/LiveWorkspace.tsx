import { useEffect, useRef, useState } from 'react';
import { Mic, MicOff, AlertCircle } from 'lucide-react';
import { useAppStore } from '../../stores/useAppStore';
import { OutputActions } from '../../components/OutputActions';

const WS_BASE =
  import.meta.env.VITE_WS_BASE_URL ||
  `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/api/v1`;

export function LiveWorkspace() {
  const { sourceLanguage, targetLanguage, style, setDetectedLanguage } = useAppStore();
  const [status, setStatus] = useState<'idle' | 'listening'>('idle');
  const [seconds, setSeconds] = useState(0);
  const [originalLines, setOriginalLines] = useState<string[]>([]);
  const [translatedLines, setTranslatedLines] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    if (status !== 'listening') return;
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [status]);

  const stopSession = () => {
    try {
      recognitionRef.current?.stop();
    } catch {
      // ignore
    }
    try {
      wsRef.current?.close();
    } catch {
      // ignore
    }
    setStatus('idle');
  };

  const startSession = async () => {
    setError(null);
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError('Web Speech Recognition is not supported in this browser. Please use Chrome, Edge, or Safari.');
      return;
    }

    try {
      await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError('Microphone access denied. Please grant microphone permission in your browser settings.');
      return;
    }

    try {
      const ws = new WebSocket(`${WS_BASE}/live/translate`);
      wsRef.current = ws;

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.status === 'ok') {
            setTranslatedLines((prev) => [...prev, data.translated_text]);
            if (data.detected_language) setDetectedLanguage(data.detected_language);
          } else if (data.status === 'error') {
            setError(data.detail || 'WebSocket live translation error.');
          }
        } catch {
          // ignore parsing error
        }
      };

      ws.onerror = () => {
        setError('Real-time streaming connection error. Reconnecting...');
      };

      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = false;
      recognition.lang =
        sourceLanguage === 'ta' ? 'ta-IN' : sourceLanguage === 'auto' ? 'ta-IN' : sourceLanguage;

      recognition.onresult = (event: any) => {
        const last = event.results[event.results.length - 1];
        if (last && last.isFinal) {
          const text = last[0].transcript.trim();
          if (text) {
            setOriginalLines((prev) => [...prev, text]);
            if (ws.readyState === WebSocket.OPEN) {
              ws.send(
                JSON.stringify({
                  text,
                  source_language: sourceLanguage,
                  target_language: targetLanguage,
                  style,
                })
              );
            }
          }
        }
      };

      recognition.onerror = (e: any) => {
        if (e.error !== 'no-speech') {
          setError(`Microphone speech error: ${e.error}`);
        }
      };

      recognition.start();
      recognitionRef.current = recognition;
      setSeconds(0);
      setStatus('listening');
    } catch (err: any) {
      setError(err.message || 'Could not initiate live translation session.');
    }
  };

  const handleClear = () => {
    setOriginalLines([]);
    setTranslatedLines([]);
    setError(null);
  };

  const formatTime = (s: number) =>
    `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;

  const accumulatedTranslated = translatedLines.join(' ');

  return (
    <div className="space-y-5">
      {/* Central Microphone Control Bar */}
      <div className="flex flex-col items-center justify-center rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-6 text-center shadow-sm">
        <button
          type="button"
          onClick={status === 'idle' ? startSession : stopSession}
          className={`flex h-16 w-16 items-center justify-center rounded-full transition-all duration-200 ${
            status === 'listening'
              ? 'bg-[var(--ink)] text-[var(--bg)] ring-4 ring-[var(--mist)] scale-105'
              : 'btn-primary'
          }`}
          aria-label={status === 'idle' ? 'Start Live Translation' : 'Stop Live Translation'}
        >
          {status === 'listening' ? (
            <MicOff className="h-6 w-6" />
          ) : (
            <Mic className="h-6 w-6" />
          )}
        </button>

        <div className="mt-3 flex items-center gap-2 text-sm font-semibold text-[var(--ink)]">
          <span className={`inline-block h-2 w-2 rounded-full ${status === 'listening' ? 'bg-[var(--ink)] animate-ping' : 'bg-[var(--steel)]'}`} />
          <span>
            {status === 'idle'
              ? 'Click to start real-time speech translation'
              : `Listening actively · ${formatTime(seconds)}`}
          </span>
        </div>

        <p className="mt-1 text-xs text-[var(--steel)]">
          Speak clearly into your microphone in Tamil, English, or any supported language.
        </p>
      </div>

      {/* Monochrome Notice if Error */}
      {error && (
        <div className="monochrome-error-box flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-[var(--ink)]" />
            <span className="text-xs font-medium">{error}</span>
          </div>
          <button
            type="button"
            onClick={startSession}
            className="text-xs font-bold underline hover:opacity-80"
          >
            Retry
          </button>
        </div>
      )}

      {/* Dual Live Transcripts (Side by side on desktop) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Spoken original */}
        <div className="flex min-h-[300px] flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
              Spoken Stream
            </span>
            {originalLines.length > 0 && (
              <button
                type="button"
                onClick={handleClear}
                className="text-xs text-[var(--steel)] hover:text-[var(--ink)]"
              >
                Clear
              </button>
            )}
          </div>

          <div className="tamil-text flex-1 overflow-y-auto rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4 text-sm leading-relaxed text-[var(--ink)]">
            {originalLines.length > 0 ? (
              <div className="space-y-1.5">
                {originalLines.map((line, idx) => (
                  <p key={idx} className="border-b border-[var(--mist)]/50 pb-1 last:border-b-0">
                    {line}
                  </p>
                ))}
              </div>
            ) : (
              <div className="flex h-full min-h-[140px] items-center justify-center text-center">
                <p className="text-xs text-[var(--steel)]/60">
                  {status === 'listening' ? 'Listening for speech...' : 'Press the mic button to begin listening.'}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Live Translation */}
        <div className="flex min-h-[300px] flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
              Live Translation
            </span>
            <span className="font-mono text-xs text-[var(--steel)]">
              {translatedLines.length} segments
            </span>
          </div>

          <div className="tamil-text flex-1 overflow-y-auto rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4 text-sm leading-relaxed text-[var(--ink)]">
            {translatedLines.length > 0 ? (
              <div className="space-y-1.5">
                {translatedLines.map((line, idx) => (
                  <p key={idx} className="border-b border-[var(--mist)]/50 pb-1 last:border-b-0">
                    {line}
                  </p>
                ))}
              </div>
            ) : (
              <div className="flex h-full min-h-[140px] items-center justify-center text-center">
                <p className="text-xs text-[var(--steel)]/60">
                  Translated stream will appear here in real time...
                </p>
              </div>
            )}
          </div>

          <div className="mt-3">
            <OutputActions
              text={accumulatedTranslated}
              language={targetLanguage}
              onRegenerate={undefined}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
