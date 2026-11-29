import { useState } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  FileAudio,
  AlertCircle,
  RotateCcw,
  Trash2,
  Download,
  Languages,
  Subtitles,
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

  return (
    <div className="space-y-4">
      {!file ? (
        <div
          {...getRootProps()}
          className={`flex min-h-[300px] cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-all ${
            isDragActive
              ? 'border-[var(--ink)] bg-[var(--surface-raised)]'
              : 'border-[var(--mist)] bg-[var(--card-bg)] hover:border-[var(--ink)] hover:shadow-sm'
          }`}
        >
          <input {...getInputProps()} aria-label="Upload audio for transcription and translation" />
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)]">
            <FileAudio className="h-6 w-6 text-[var(--ink)]" />
          </div>
          <h3 className="text-base font-semibold text-[var(--ink)]">
            Drop an audio recording here, or click to upload
          </h3>
          <p className="mt-1 text-xs text-[var(--steel)] max-w-md">
            Supports MP3, WAV, M4A, AAC, OGG, FLAC, WEBM. Transcribes speech and translates into Tamil or other supported languages.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {/* File Audio Bar & Native Player */}
          <div className="flex flex-col gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)]">
                  <FileAudio className="h-5 w-5 text-[var(--ink)]" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-[var(--ink)]">{file.name}</p>
                  <p className="text-xs text-[var(--steel)]">
                    {(file.size / 1024).toFixed(1)} KB {durationMs ? `· ${durationMs}ms` : ''}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => processAudio(file)}
                  disabled={loading}
                  className="btn-secondary flex items-center gap-1.5 py-1.5 text-xs font-semibold"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  <span>Reprocess</span>
                </button>
                <button
                  type="button"
                  onClick={handleReset}
                  className="flex items-center gap-1.5 rounded-xl border border-[var(--mist)] px-3 py-1.5 text-xs text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)]"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  <span>Remove</span>
                </button>
              </div>
            </div>

            {audioUrl && (
              <audio
                controls
                src={audioUrl}
                className="mt-1 w-full rounded-lg outline-none"
              />
            )}
          </div>

          {/* Error Banner */}
          {error && (
            <div className="monochrome-error-box flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 text-[var(--ink)]" />
                <span className="text-xs font-medium">{error}</span>
              </div>
              <button
                type="button"
                onClick={() => processAudio(file)}
                className="text-xs font-bold underline hover:opacity-80"
              >
                Retry
              </button>
            </div>
          )}

          {/* Dual Panel Workspace: Transcript | Translation */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Transcript */}
            <div className="flex min-h-[300px] flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                  Original Speech (Transcript)
                </span>
                <span className="text-xs text-[var(--steel)]">
                  {transcript.length > 0
                    ? `${segments.length > 0 ? `${segments.length} cues · ` : ''}${transcript.split(/\s+/).length} words`
                    : ''}
                </span>
              </div>

              <div className="tamil-text flex-1 overflow-y-auto rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4 text-sm leading-relaxed text-[var(--ink)]">
                {loading ? (
                  <div className="space-y-3 pt-2">
                    <div className="skeleton-shimmer h-4 w-5/6 rounded-md" />
                    <div className="skeleton-shimmer h-4 w-full rounded-md" />
                    <div className="skeleton-shimmer h-4 w-4/6 rounded-md" />
                  </div>
                ) : transcript ? (
                  transcript
                ) : (
                  <span className="text-xs text-[var(--steel)]/60">Audio transcription will appear here...</span>
                )}
              </div>

              {transcript && (
                <div className="mt-3 flex items-center justify-end">
                  <button
                    type="button"
                    onClick={handleRetranslateTranscript}
                    disabled={loading}
                    className="btn-secondary py-1 text-xs"
                  >
                    Retranslate to target
                  </button>
                </div>
              )}
            </div>

            {/* Translation Output */}
            <div className="flex min-h-[300px] flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-5">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                  Translated Audio Text
                </span>
                <Languages className="h-4 w-4 text-[var(--steel)]" />
              </div>

              <div className="tamil-text flex-1 overflow-y-auto rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-4 text-sm leading-relaxed text-[var(--ink)]">
                {loading ? (
                  <div className="space-y-3 pt-2">
                    <div className="skeleton-shimmer h-4 w-4/6 rounded-md" />
                    <div className="skeleton-shimmer h-4 w-full rounded-md" />
                    <div className="skeleton-shimmer h-4 w-3/4 rounded-md" />
                  </div>
                ) : translated ? (
                  translated
                ) : (
                  <span className="text-xs text-[var(--steel)]/60">Audio translation will appear here...</span>
                )}
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--mist)] pt-3">
                <div className="flex items-center gap-1.5">
                  {srt && (
                    <button
                      type="button"
                      onClick={() => downloadSubtitle(srt, 'srt')}
                      className="flex items-center gap-1 rounded-lg border border-[var(--mist)] px-2 py-1 text-[11px] font-medium text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)]"
                    >
                      <Subtitles className="h-3 w-3" />
                      <span>SRT</span>
                    </button>
                  )}
                  {vtt && (
                    <button
                      type="button"
                      onClick={() => downloadSubtitle(vtt, 'vtt')}
                      className="flex items-center gap-1 rounded-lg border border-[var(--mist)] px-2 py-1 text-[11px] font-medium text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)]"
                    >
                      <Download className="h-3 w-3" />
                      <span>VTT</span>
                    </button>
                  )}
                </div>

                <OutputActions
                  text={translated}
                  language={targetLanguage}
                  onRegenerate={() => file && processAudio(file)}
                  downloadFilename={`mozhi-audio-${file.name}.txt`}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
