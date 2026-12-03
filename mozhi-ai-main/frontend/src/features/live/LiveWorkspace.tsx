import { useEffect, useRef, useState } from 'react';
import { Mic, MicOff, AlertCircle, Radio, Sparkles } from 'lucide-react';
import { useAppStore } from '../../stores/useAppStore';
import { OutputActions } from '../../components/OutputActions';
import { translationApi } from '../../api/translation';
import { getApiBaseUrl, shouldUseStandaloneMobile } from '../../api/client';

function getWsBaseUrl(): string {
  if (import.meta.env.VITE_WS_BASE_URL) {
    return import.meta.env.VITE_WS_BASE_URL;
  }
  try {
    const apiUrl = getApiBaseUrl();
    if (apiUrl.startsWith('http://') || apiUrl.startsWith('https://')) {
      return apiUrl.replace(/^http/, 'ws');
    }
  } catch {
    // fallback
  }
  return `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/api/v1`;
}

export function LiveWorkspace() {
  const { sourceLanguage, targetLanguage, style, setDetectedLanguage } = useAppStore();
  const [status, setStatus] = useState<'idle' | 'listening'>('idle');
  const [seconds, setSeconds] = useState(0);
  const [originalLines, setOriginalLines] = useState<string[]>([]);
  const [translatedLines, setTranslatedLines] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const recognitionRef = useRef<any>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    if (status !== 'listening') return;
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [status]);

  // Audio waveform animation when listening
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;
    let phase = 0;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const width = canvas.width;
      const height = canvas.height;
      const midY = height / 2;

      phase += status === 'listening' ? 0.08 : 0.02;

      ctx.beginPath();
      ctx.moveTo(0, midY);

      for (let x = 0; x < width; x += 3) {
        const amp = status === 'listening' ? 18 : 3;
        const y =
          midY +
          Math.sin(x * 0.03 + phase) * amp * 0.6 +
          Math.cos(x * 0.06 - phase * 0.8) * amp * 0.4;
        ctx.lineTo(x, y);
      }

      const grad = ctx.createLinearGradient(0, 0, width, 0);
      grad.addColorStop(0, '#f59e0b');
      grad.addColorStop(0.5, '#ec4899');
      grad.addColorStop(1, '#06b6d4');

      ctx.strokeStyle = grad;
      ctx.lineWidth = status === 'listening' ? 2.5 : 1.5;
      ctx.shadowBlur = status === 'listening' ? 10 : 0;
      ctx.shadowColor = '#ec4899';
      ctx.stroke();
      ctx.shadowBlur = 0;

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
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
      let ws: WebSocket | null = null;
      if (!shouldUseStandaloneMobile()) {
        try {
          ws = new WebSocket(`${getWsBaseUrl()}/live/translate`);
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
            // Silently fall back to HTTP/mobile translation per spoken segment
          };
        } catch {
          ws = null;
        }
      }

      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = false;
      recognition.lang =
        sourceLanguage === 'ta' ? 'ta-IN' : sourceLanguage === 'auto' ? 'ta-IN' : sourceLanguage;

      recognition.onresult = async (event: any) => {
        const last = event.results[event.results.length - 1];
        if (last && last.isFinal) {
          const text = last[0].transcript.trim();
          if (text) {
            setOriginalLines((prev) => [...prev, text]);
            if (ws && ws.readyState === WebSocket.OPEN) {
              ws.send(
                JSON.stringify({
                  text,
                  source_language: sourceLanguage,
                  target_language: targetLanguage,
                  style,
                })
              );
            } else {
              try {
                const res = await translationApi.translateText({
                  text,
                  source_language: sourceLanguage,
                  target_language: targetLanguage,
                  style,
                });
                setTranslatedLines((prev) => [...prev, res.translated_content]);
                if (res.detected_language) setDetectedLanguage(res.detected_language);
              } catch {
                // Keep live session uninterrupted
              }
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
      {/* Central Holographic Microphone Control Stage */}
      <div className="relative flex flex-col items-center justify-center rounded-3xl border border-rose-500/30 bg-gradient-to-b from-[#140b28]/90 via-[#190f33]/90 to-[#0c061a]/95 p-8 text-center shadow-2xl backdrop-blur-2xl overflow-hidden">
        {/* Ambient Pulsing Glowing Rings */}
        {status === 'listening' && (
          <>
            <div className="absolute w-52 h-52 rounded-full border border-rose-500/40 animate-ping pointer-events-none" />
            <div className="absolute w-72 h-72 rounded-full border border-amber-500/30 animate-pulse pointer-events-none" />
            <div className="absolute w-96 h-96 rounded-full border border-cyan-500/20 pointer-events-none" />
          </>
        )}

        {/* Big Mic Button with Holographic Glow */}
        <div className="relative my-2">
          <button
            type="button"
            onClick={status === 'idle' ? startSession : stopSession}
            className={`relative z-10 flex h-20 w-20 items-center justify-center rounded-full transition-all duration-300 cursor-pointer ${
              status === 'listening'
                ? 'bg-gradient-to-tr from-rose-600 to-amber-500 text-white shadow-[0_0_40px_rgba(244,63,94,0.65)] scale-110'
                : 'bg-gradient-to-tr from-amber-500 via-orange-500 to-rose-600 text-white shadow-[0_4px_25px_rgba(245,158,11,0.45)] hover:scale-105'
            }`}
            aria-label={status === 'idle' ? 'Start Live Translation' : 'Stop Live Translation'}
          >
            {status === 'listening' ? (
              <MicOff className="h-8 w-8 animate-pulse" />
            ) : (
              <Mic className="h-8 w-8" />
            )}
          </button>
        </div>

        {/* Live Audio Waveform Canvas */}
        <div className="w-full max-w-md h-12 my-2 overflow-hidden">
          <canvas ref={canvasRef} width={450} height={48} className="w-full h-full block" />
        </div>

        <div className="mt-2 flex items-center gap-2 text-sm font-bold text-white">
          <span
            className={`inline-block h-2.5 w-2.5 rounded-full ${
              status === 'listening' ? 'bg-rose-500 animate-ping shadow-[0_0_12px_#f43f5e]' : 'bg-neutral-500'
            }`}
          />
          <span>
            {status === 'idle'
              ? 'Click to start live speech translation stream'
              : `Live Speech Streaming · ${formatTime(seconds)}`}
          </span>
        </div>

        <p className="mt-1.5 text-xs text-neutral-300 max-w-sm leading-relaxed">
          Speak in Tamil, English, or any supported language. Continuous speech transcription and instant bidirectional synthesis.
        </p>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="flex items-center justify-between rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-rose-300">
          <div className="flex items-center gap-2 text-xs font-medium">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={startSession}
            className="text-xs font-bold underline hover:opacity-80 cursor-pointer"
          >
            Retry
          </button>
        </div>
      )}

      {/* Dual Live Transcripts (Spoken Stream | Live Target Translation) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Spoken original */}
        <div className="flex min-h-[300px] flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-5 backdrop-blur-xl">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
              <Radio className="h-3.5 w-3.5 text-rose-400" /> Spoken Input Stream
            </span>
            {originalLines.length > 0 && (
              <button
                type="button"
                onClick={handleClear}
                className="text-xs text-neutral-400 hover:text-white transition-colors cursor-pointer"
              >
                Clear
              </button>
            )}
          </div>

          <div className="font-['Noto_Sans_Tamil'] flex-1 overflow-y-auto rounded-xl border border-white/10 bg-black/40 p-4 text-sm leading-relaxed text-white">
            {originalLines.length > 0 ? (
              <div className="space-y-2">
                {originalLines.map((line, idx) => (
                  <p key={idx} className="border-b border-white/5 pb-1.5 last:border-b-0">
                    {line}
                  </p>
                ))}
              </div>
            ) : (
              <div className="flex h-full min-h-[140px] items-center justify-center text-center">
                <p className="text-xs text-neutral-400 italic">
                  {status === 'listening' ? 'Listening actively for speech input...' : 'Tap the microphone to begin listening.'}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Real-time translated output */}
        <div className="flex min-h-[300px] flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-5 backdrop-blur-xl">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-cyan-400" /> Live Target Translation
            </span>
            {translatedLines.length > 0 && (
              <span className="text-[10px] font-mono text-cyan-400">
                {translatedLines.length} UTTERANCES
              </span>
            )}
          </div>

          <div className="font-['Noto_Sans_Tamil'] flex-1 overflow-y-auto rounded-xl border border-cyan-500/20 bg-cyan-500/5 p-4 text-sm leading-relaxed text-cyan-100">
            {translatedLines.length > 0 ? (
              <div className="space-y-2">
                {translatedLines.map((line, idx) => (
                  <p key={idx} className="border-b border-cyan-500/10 pb-1.5 last:border-b-0">
                    {line}
                  </p>
                ))}
              </div>
            ) : (
              <div className="flex h-full min-h-[140px] items-center justify-center text-center">
                <p className="text-xs text-neutral-400 italic">
                  Live translation stream will populate as speech is detected.
                </p>
              </div>
            )}
          </div>

          <div className="mt-4">
            <OutputActions
              text={accumulatedTranslated}
              language={targetLanguage}
              onRegenerate={() => {}}
              downloadFilename="anbu-tamil-live-transcript.txt"
            />
          </div>
        </div>
      </div>
    </div>
  );
}
