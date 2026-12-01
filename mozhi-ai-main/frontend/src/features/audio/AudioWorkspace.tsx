import { useState, useRef, useEffect } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  FileAudio,
  AlertCircle,
  RotateCcw,
  Trash2,
  Download,
  Languages,
  Subtitles,
  Activity,
} from 'lucide-react';
import { translationApi } from '../../api/translation';
import { useAppStore } from '../../stores/useAppStore';
import type { TimestampedSegment } from '../../types/translation';
import { OutputActions } from '../../components/OutputActions';

export function AudioWorkspace() {
  const { sourceLanguage, targetLanguage, style, setDetectedLanguage } = useAppStore();

  const [file, setFile] = useState<File | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [transcript, setTranscript] = useState('');
  const [translated, setTranslated] = useState('');
  const [segments, setSegments] = useState<TimestampedSegment[]>([]);
  const [srt, setSrt] = useState('');
  const [vtt, setVtt] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [durationMs, setDurationMs] = useState<number | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const processAudio = async (selected: File) => {
    setFile(selected);
    const url = URL.createObjectURL(selected);
    setAudioUrl(url);
    setLoading(true);
    setError(null);

    try {
      const res = await translationApi.translateAudio({
        file: selected,
        source_language: sourceLanguage,
        target_language: targetLanguage,
        style,
      });

      setTranscript(res.original_content || '');
      setTranslated(res.translated_content || '');
      setSegments((res as any).segments || []);
      setSrt(res.metadata?.srt || '');
      setVtt(res.metadata?.vtt || '');
      if (res.detected_language) {
        setDetectedLanguage(res.detected_language);
      }
      setDurationMs(res.processing_duration_ms || null);
    } catch (err: any) {
      setError(err.message || 'Audio transcription and translation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleRetranslateTranscript = async () => {
    if (!transcript.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await translationApi.translateText({
        text: transcript,
        source_language: sourceLanguage,
        target_language: targetLanguage,
        style,
      });
      setTranslated(res.translated_content);
      setDurationMs(res.processing_duration_ms || null);
    } catch (err: any) {
      setError(err.message || 'Retranslation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
    }
    setFile(null);
    setAudioUrl(null);
    setTranscript('');
    setTranslated('');
    setSegments([]);
    setSrt('');
    setVtt('');
    setError(null);
    setDurationMs(null);
    setIsPlaying(false);
  };

  const downloadSubtitle = (content: string, ext: 'srt' | 'vtt') => {
    const filename = `${file ? file.name.replace(/\.[^/.]+$/, '') : 'audio'}.${ext}`;
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { 'audio/*': ['.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.webm'] },
    maxFiles: 1,
    onDrop: (accepted) => {
      if (accepted && accepted[0]) {
        processAudio(accepted[0]);
      }
    },
  });

  // Animated Waveform & Frequency Bars Simulation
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
      const bars = 36;
      const barWidth = width / bars - 2;

      phase += isPlaying ? 0.08 : loading ? 0.05 : 0.015;

      for (let i = 0; i < bars; i++) {
        const x = i * (barWidth + 2);
        // Harmonic height
        const wave =
          Math.sin(phase + i * 0.3) * 0.35 +
          Math.cos(phase * 1.5 + i * 0.2) * 0.25 +
          Math.sin(phase * 0.7 + i * 0.5) * 0.4;

        const activity = isPlaying ? 0.9 : loading ? 0.6 : 0.15;
        const normalized = Math.max(0.08, (wave + 1) * 0.5 * activity);
        const barHeight = normalized * (height - 8);
        const y = height - barHeight;

        const grad = ctx.createLinearGradient(0, y, 0, height);
        grad.addColorStop(0, '#f59e0b'); // Amber
        grad.addColorStop(0.5, '#8b5cf6'); // Violet
        grad.addColorStop(1, '#06b6d4'); // Cyan

        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.roundRect(x, y, barWidth, barHeight, 3);
        ctx.fill();
      }

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, [isPlaying, loading]);

  return (
    <div className="space-y-5">
      {!file ? (
        <div
          {...getRootProps()}
          className={`group relative flex min-h-[300px] cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed p-8 text-center transition-all overflow-hidden ${
            isDragActive
              ? 'border-violet-400 bg-violet-500/10 shadow-[0_0_30px_rgba(139,92,246,0.25)]'
              : 'border-white/20 bg-gradient-to-b from-white/5 to-white/[0.02] hover:border-violet-400/80 hover:shadow-[0_8px_30px_rgba(139,92,246,0.15)] backdrop-blur-xl'
          }`}
        >
          <input {...getInputProps()} aria-label="Upload audio for transcription and translation" />
          <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-violet-400/40 bg-gradient-to-tr from-violet-500/20 to-amber-500/20 text-violet-300 shadow-[0_0_25px_rgba(139,92,246,0.3)] group-hover:scale-105 transition-transform">
            <FileAudio className="h-8 w-8 text-violet-300 animate-pulse" />
          </div>
          <h3 className="text-base sm:text-lg font-bold text-white tracking-wide">
            Drop an audio recording, or click to upload
          </h3>
          <p className="mt-2 text-xs text-neutral-300 max-w-md leading-relaxed">
            Supports MP3, WAV, M4A, AAC, OGG, FLAC, WEBM. Multilingual speech recognition, Tamil dialect transcription, and subtitle generation.
          </p>
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-[10px] uppercase font-mono tracking-wider text-violet-300/80">
            <span className="px-2.5 py-1 rounded-md border border-violet-500/30 bg-violet-500/10">Whisper Core</span>
            <span className="px-2.5 py-1 rounded-md border border-amber-500/30 bg-amber-500/10">Tamil Dialects</span>
            <span className="px-2.5 py-1 rounded-md border border-cyan-500/30 bg-cyan-500/10">SRT / VTT Export</span>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {/* File Audio Bar with Interactive Visualizer */}
          <div className="flex flex-col gap-3 rounded-2xl border border-violet-500/30 bg-gradient-to-r from-[#0c102c]/90 via-[#101438]/90 to-[#080c22]/90 p-5 shadow-lg backdrop-blur-xl">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-violet-400/40 bg-violet-500/15 shadow-[0_0_15px_rgba(139,92,246,0.3)]">
                  <FileAudio className="h-5 w-5 text-violet-300" />
                </div>
                <div>
                  <p className="text-sm font-bold text-white flex items-center gap-2">
                    <span>{file.name}</span>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-full border border-violet-400/40 bg-violet-500/15 text-violet-300">
                      {isPlaying ? 'PLAYING' : loading ? 'TRANSCRIBING' : 'READY'}
                    </span>
                  </p>
                  <p className="text-xs text-neutral-300">
                    {(file.size / 1024).toFixed(1)} KB {durationMs ? `· Completed in ${durationMs}ms` : ''}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => processAudio(file)}
                  disabled={loading}
                  className="flex items-center gap-1.5 rounded-xl border border-violet-400/40 bg-violet-500/15 px-3 py-1.5 text-xs font-bold text-violet-300 hover:bg-violet-500/25 transition-all shadow-xs cursor-pointer"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  <span>Reprocess</span>
                </button>
                <button
                  type="button"
                  onClick={handleReset}
                  className="flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-neutral-300 hover:text-white hover:bg-white/10 transition-all cursor-pointer"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  <span>Remove</span>
                </button>
              </div>
            </div>

            {/* 36-Band Dynamic Holographic Spectrum Visualizer */}
            <div className="w-full h-14 bg-black/40 rounded-xl border border-white/10 p-2 overflow-hidden flex items-center justify-center">
              <canvas ref={canvasRef} width={640} height={48} className="w-full h-full block" />
            </div>

            {/* Audio Element */}
            {audioUrl && (
              <audio
                ref={audioRef}
                controls
                src={audioUrl}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                onEnded={() => setIsPlaying(false)}
                className="w-full rounded-lg outline-none mt-1"
              />
            )}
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
                onClick={() => processAudio(file)}
                className="text-xs font-bold underline hover:opacity-80 cursor-pointer"
              >
                Retry
              </button>
            </div>
          )}

          {/* Dual Panel Workspace: Transcript | Translation */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Transcript */}
            <div className="flex min-h-[300px] flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-5 backdrop-blur-xl">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
                  <Activity className="h-3.5 w-3.5 text-violet-400" /> Speech Transcript
                </span>
                <span className="text-xs text-neutral-400 font-mono">
                  {transcript.length > 0
                    ? `${segments.length > 0 ? `${segments.length} cues · ` : ''}${transcript.split(/\s+/).length} words`
                    : ''}
                </span>
              </div>

              <div className="font-['Noto_Sans_Tamil'] flex-1 overflow-y-auto rounded-xl border border-white/10 bg-black/40 p-4 text-sm leading-relaxed text-white">
                {loading ? (
                  <div className="space-y-3 pt-2">
                    <div className="h-4 w-5/6 rounded-md bg-white/10 animate-pulse" />
                    <div className="h-4 w-full rounded-md bg-white/10 animate-pulse" />
                    <div className="h-4 w-3/4 rounded-md bg-white/10 animate-pulse" />
                  </div>
                ) : transcript ? (
                  transcript
                ) : (
                  <span className="text-xs text-neutral-400 italic">No speech detected yet...</span>
                )}
              </div>

              {/* Subtitle Downloads */}
              {(srt || vtt) && (
                <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-white/10 pt-3">
                  <span className="text-[11px] font-semibold text-neutral-400 flex items-center gap-1">
                    <Subtitles className="h-3.5 w-3.5" /> Subtitles:
                  </span>
                  {srt && (
                    <button
                      type="button"
                      onClick={() => downloadSubtitle(srt, 'srt')}
                      className="flex items-center gap-1 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-neutral-300 hover:text-white hover:bg-white/10 transition-colors"
                    >
                      <Download className="h-3 w-3" />
                      <span>.SRT</span>
                    </button>
                  )}
                  {vtt && (
                    <button
                      type="button"
                      onClick={() => downloadSubtitle(vtt, 'vtt')}
                      className="flex items-center gap-1 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-neutral-300 hover:text-white hover:bg-white/10 transition-colors"
                    >
                      <Download className="h-3 w-3" />
                      <span>.VTT</span>
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* Translation */}
            <div className="flex min-h-[300px] flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-5 backdrop-blur-xl">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
                  <Languages className="h-3.5 w-3.5 text-amber-400" /> Translation
                </span>
                {translated && (
                  <button
                    type="button"
                    onClick={handleRetranslateTranscript}
                    disabled={loading}
                    className="flex items-center gap-1 text-[11px] text-amber-400 hover:text-amber-300 transition-colors cursor-pointer"
                  >
                    <RotateCcw className="h-3 w-3" />
                    <span>Retranslate</span>
                  </button>
                )}
              </div>

              <div className="font-['Noto_Sans_Tamil'] flex-1 overflow-y-auto rounded-xl border border-amber-500/20 bg-amber-500/5 p-4 text-sm leading-relaxed text-amber-100">
                {loading ? (
                  <div className="space-y-3 pt-2">
                    <div className="h-4 w-4/6 rounded-md bg-amber-500/20 animate-pulse" />
                    <div className="h-4 w-full rounded-md bg-amber-500/20 animate-pulse" />
                    <div className="h-4 w-5/6 rounded-md bg-amber-500/20 animate-pulse" />
                  </div>
                ) : translated ? (
                  translated
                ) : (
                  <span className="text-xs text-neutral-400 italic">Translation will appear here...</span>
                )}
              </div>

              <div className="mt-4">
                <OutputActions
                  text={translated}
                  language={targetLanguage}
                  onRegenerate={handleRetranslateTranscript}
                  downloadFilename={`anbu-tamil-audio-${file.name}.txt`}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
