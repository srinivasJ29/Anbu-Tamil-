import { useEffect, useRef, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Image as ImageIcon,
  Camera,
  Loader2,
  RotateCw,
  ZoomIn,
  ZoomOut,
  Trash2,
  BookOpen,
  FileText,
  FileCode,
  X,
  Volume2,
  Square
} from 'lucide-react';
import { api } from '../../services/api';
import { useAppStore } from '../../stores/useAppStore';
import { OutputActions } from '../../components/OutputActions';

type ImageViewMode = 'text' | 'side-by-side' | 'overlay';

interface ThirukkuralMeta {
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

export function ImageWorkspace() {
  const { sourceLanguage, targetLanguage, style, pendingFile, setPendingFile, setDetectedLanguage } =
    useAppStore();

  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [rotation, setRotation] = useState(0);
  const [viewMode, setViewMode] = useState<ImageViewMode>('side-by-side');
  const [extractedText, setExtractedText] = useState('');
  const [translatedText, setTranslatedText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Thirukkural Intelligence & Pipeline details
  const [thirukkuralData, setThirukkuralData] = useState<ThirukkuralMeta | null>(null);
  const [activeCommentaryTab, setActiveCommentaryTab] = useState<'mv' | 'sp' | 'mk' | 'gen'>('mv');
  const [pipelineTiming, setPipelineTiming] = useState<{ ocr_ms?: number; translation_ms?: number; total_ms?: number } | null>(null);
  const [providerUsed, setProviderUsed] = useState<string>('');

  // Voice & Speech Synthesis (Phase 16)
  const [playingAudio, setPlayingAudio] = useState<'tamil' | 'english' | 'kural' | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stopAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setPlayingAudio(null);
  };

  const playTTS = (text: string, lang: 'ta' | 'en', id: 'tamil' | 'english' | 'kural') => {
    if (playingAudio === id) {
      stopAudio();
      return;
    }
    stopAudio();
    setPlayingAudio(id);

    const audioUrl = `/api/v1/tamilvision/tts?text=${encodeURIComponent(text)}&lang=${lang}`;
    const audio = new Audio(audioUrl);
    audioRef.current = audio;

    audio.onended = () => setPlayingAudio(null);
    audio.onerror = () => {
      if ('speechSynthesis' in window) {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = lang === 'ta' ? 'ta-IN' : 'en-US';
        utterance.onend = () => setPlayingAudio(null);
        utterance.onerror = () => setPlayingAudio(null);
        window.speechSynthesis.speak(utterance);
      } else {
        setPlayingAudio(null);
      }
    };

    audio.play().catch(() => {
      if ('speechSynthesis' in window) {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = lang === 'ta' ? 'ta-IN' : 'en-US';
        utterance.onend = () => setPlayingAudio(null);
        utterance.onerror = () => setPlayingAudio(null);
        window.speechSynthesis.speak(utterance);
      } else {
        setPlayingAudio(null);
      }
    });
  };

  useEffect(() => {
    return () => {
      stopAudio();
    };
  }, []);

  // Camera Capture State
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);

  const startCamera = async () => {
    setIsCameraOpen(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }
      });
      mediaStreamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (err: any) {
      console.error('Camera access failed:', err);
      setError('Could not access camera. Please check browser permissions.');
      setIsCameraOpen(false);
    }
  };

  const stopCamera = () => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    setIsCameraOpen(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
      canvas.toBlob((blob) => {
        if (blob) {
          const capturedFile = new File([blob], `camera-capture-${Date.now()}.jpg`, { type: 'image/jpeg' });
          stopCamera();
          processFile(capturedFile);
        }
      }, 'image/jpeg', 0.95);
    }
  };

  const processFile = async (selected: File) => {
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
    setLoading(true);
    setError(null);
    setThirukkuralData(null);
    setPipelineTiming(null);

    try {
      const res = await api.translateImage({
        file: selected,
        source_language: sourceLanguage,
        target_language: targetLanguage,
        style,
      });

      setExtractedText(res.original_content);
      setTranslatedText(res.translated_content);
      setDetectedLanguage(res.detected_language);
      setProviderUsed(res.provider);

      // Check for Thirukkural metadata
      if (res.metadata?.thirukkural) {
        setThirukkuralData(res.metadata.thirukkural);
      }
      if (res.processing_duration_ms) {
        setPipelineTiming({ total_ms: res.processing_duration_ms });
      }
    } catch (err: any) {
      setError(err.message || 'Image OCR/translation failed.');
    } finally {
      setLoading(false);
    }
  };

  const downloadJsonReport = () => {
    if (!file) return;
    const reportData = {
      filename: file.name,
      file_size_bytes: file.size,
      processed_at: new Date().toISOString(),
      extracted_tamil: extractedText,
      translated_english: translatedText,
      provider: providerUsed,
      thirukkural: thirukkuralData,
      timing: pipelineTiming
    };
    const blob = new Blob([JSON.stringify(reportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${file.name}-translation-report.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadHtmlReport = () => {
    if (!file) return;
    const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>TamilVision AI Translation Report - ${file.name}</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; max-width: 800px; margin: 40px auto; padding: 20px; color: #1e293b; }
    h1 { color: #0284c7; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; }
    .card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin-bottom: 20px; }
    .tamil { font-size: 1.15rem; color: #0f172a; white-space: pre-wrap; font-family: 'Noto Sans Tamil', serif; }
    .english { font-size: 1.1rem; color: #334155; white-space: pre-wrap; }
    .kural-badge { display: inline-block; background: #f59e0b; color: white; padding: 4px 10px; border-radius: 6px; font-weight: bold; font-size: 0.85rem; margin-bottom: 12px; }
    .footer { font-size: 0.8rem; color: #94a3b8; text-align: center; margin-top: 40px; }
  </style>
</head>
<body>
  <h1>TamilVision AI – Translation Report</h1>
  <p><strong>Document:</strong> ${file.name} | <strong>Date:</strong> ${new Date().toLocaleString()}</p>
  ${thirukkuralData ? `
  <div class="card" style="border-color: #f59e0b; background: #fffbeb;">
    <div class="kural-badge">திருக்குறள் #${thirukkuralData.kural_no}</div>
    <div class="tamil"><strong>${thirukkuralData.line1}</strong><br><strong>${thirukkuralData.line2}</strong></div>
    <p style="margin-top: 12px; font-style: italic;">"${thirukkuralData.english_translation}"</p>
    <hr style="border: 0; border-top: 1px solid #fde68a; margin: 12px 0;">
    <p><strong>மு. வரதராசன் உரை:</strong> ${thirukkuralData.commentaries.mu_varadarajan}</p>
    <p><strong>சாலமன் பாப்பையா உரை:</strong> ${thirukkuralData.commentaries.solomon_pappaiah}</p>
  </div>` : ''}
  <div class="card">
    <h3>Original Extracted Tamil Text</h3>
    <div class="tamil">${extractedText}</div>
  </div>
  <div class="card">
    <h3>English Translation</h3>
    <div class="english">${translatedText}</div>
  </div>
  <div class="footer">Generated by TamilVision AI – Intelligent Tamil Image Recognition & Translation Platform</div>
</body>
</html>`;
    const blob = new Blob([htmlContent], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${file.name}-translation-report.html`;
    a.click();
    URL.revokeObjectURL(url);
  };

  useEffect(() => {
    if (pendingFile) {
      processFile(pendingFile);
      setPendingFile(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingFile]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { 'image/*': ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.heic', '.tif', '.tiff'] },
    maxFiles: 1,
    onDrop: (accepted) => {
      if (accepted[0]) processFile(accepted[0]);
    },
  });

  return (
    <div className="space-y-4">
      {/* Camera Capture Modal */}
      {isCameraOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="relative flex max-w-xl w-full flex-col overflow-hidden rounded-3xl border border-[var(--border)] bg-[var(--surface)] shadow-2xl">
            <div className="flex items-center justify-between border-b border-[var(--border)] p-4">
              <div className="flex items-center gap-2">
                <Camera className="h-5 w-5 text-[var(--primary)]" />
                <h3 className="text-sm font-bold text-[var(--text)]">Capture Tamil Document / Text</h3>
              </div>
              <button
                type="button"
                onClick={stopCamera}
                className="rounded-xl border border-[var(--border)] p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden">
              <video ref={videoRef} autoPlay playsInline className="h-full w-full object-cover" />
              <div className="pointer-events-none absolute inset-6 rounded-2xl border-2 border-dashed border-white/50" />
            </div>
            <div className="flex items-center justify-between p-4 bg-[var(--bg)]/50">
              <span className="text-xs text-[var(--text-secondary)]">Align Tamil text inside the frame and snap</span>
              <button
                type="button"
                onClick={capturePhoto}
                className="flex items-center gap-2 rounded-2xl bg-[var(--primary)] px-6 py-2.5 text-sm font-bold text-white shadow-lg shadow-[var(--primary)]/30 hover:opacity-90 transition"
              >
                <Camera className="h-4 w-4" />
                <span>Capture Photo</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {!file ? (
        <div className="space-y-3">
          <div
            {...getRootProps()}
            className={`flex min-h-[260px] cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed p-8 text-center transition-all ${
              isDragActive
                ? 'border-[var(--primary)] bg-[var(--primary)]/5 scale-[1.01]'
                : 'border-[var(--border)] bg-[var(--surface)] hover:border-[var(--primary)]/50 shadow-sm'
            }`}
          >
            <input {...getInputProps()} />
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-[var(--primary)]/10 text-[var(--primary)]">
              <ImageIcon className="h-7 w-7" />
            </div>
            <p className="text-base font-bold text-[var(--text)]">
              Drop an image here, or click to upload
            </p>
            <p className="mt-1 text-xs text-[var(--text-secondary)] max-w-md">
              High-accuracy Tamil OCR for printed documents, handwritten notes, photographs, books, and Thirukkural couplets
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-[11px] text-[var(--text-secondary)]">
              <span className="rounded-lg bg-[var(--bg)] px-2.5 py-1 font-mono">PNG</span>
              <span className="rounded-lg bg-[var(--bg)] px-2.5 py-1 font-mono">JPG</span>
              <span className="rounded-lg bg-[var(--bg)] px-2.5 py-1 font-mono">TIFF</span>
              <span className="rounded-lg bg-[var(--bg)] px-2.5 py-1 font-mono">WEBP</span>
            </div>
          </div>

          <div className="flex items-center justify-center">
            <button
              type="button"
              onClick={startCamera}
              className="flex items-center gap-2 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-5 py-2.5 text-xs font-semibold text-[var(--text)] shadow-sm hover:border-[var(--primary)] hover:bg-[var(--primary)]/5 transition"
            >
              <Camera className="h-4 w-4 text-[var(--primary)]" />
              <span>Take Photo with Camera</span>
            </button>
          </div>
        </div>
      ) : (
        <>
          {/* Action Bar */}
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-4 py-2.5">
            <div className="flex items-center gap-2 text-xs text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--text)]">{file.name}</span>
              <span>({(file.size / 1024).toFixed(1)} KB)</span>
              {providerUsed && (
                <span className="rounded-lg bg-[var(--bg)] px-2 py-0.5 text-[10px] font-mono text-[var(--primary)]">
                  {providerUsed}
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <div className="flex items-center gap-1 rounded-xl bg-[var(--bg)] p-1">
                {(['text', 'side-by-side', 'overlay'] as ImageViewMode[]).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setViewMode(m)}
                    className={`rounded-lg px-2.5 py-1 text-xs font-medium capitalize transition ${
                      viewMode === m
                        ? 'bg-[var(--primary)] text-white shadow-sm'
                        : 'text-[var(--text-secondary)] hover:text-[var(--text)]'
                    }`}
                  >
                    {m.replace('-', ' ')}
                  </button>
                ))}
              </div>

              <div className="h-4 w-[1px] bg-[var(--border)]" />

              <button
                type="button"
                onClick={downloadHtmlReport}
                className="flex items-center gap-1 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text)] transition"
                title="Download formatted HTML report"
              >
                <FileText className="h-3.5 w-3.5 text-blue-500" />
                <span>HTML</span>
              </button>

              <button
                type="button"
                onClick={downloadJsonReport}
                className="flex items-center gap-1 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text)] transition"
                title="Download JSON report with full metadata"
              >
                <FileCode className="h-3.5 w-3.5 text-amber-500" />
                <span>JSON</span>
              </button>

              <button
                type="button"
                onClick={() => {
                  setFile(null);
                  setPreviewUrl(null);
                  setExtractedText('');
                  setTranslatedText('');
                  setThirukkuralData(null);
                }}
                className="rounded-xl border border-[var(--border)] p-1.5 text-[var(--text-secondary)] hover:text-rose-500 transition"
                title="Remove image"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Thirukkural Literary Intelligence Banner */}
          {thirukkuralData && (
            <div className="rounded-3xl border border-amber-500/40 bg-gradient-to-br from-amber-500/10 via-amber-500/5 to-transparent p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <span className="flex items-center gap-1.5 rounded-xl bg-amber-500 text-white px-3 py-1 text-xs font-bold shadow-sm">
                    <BookOpen className="h-3.5 w-3.5" />
                    <span>திருக்குறள் #{thirukkuralData.kural_no}</span>
                  </span>
                  <span className="text-xs font-semibold text-amber-600 dark:text-amber-400">
                    Classical Couplet Identified
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => playTTS(`${thirukkuralData.line1} ${thirukkuralData.line2}`, 'ta', 'kural')}
                    className={`flex items-center gap-1.5 rounded-xl px-2.5 py-1 text-xs font-semibold transition ${
                      playingAudio === 'kural'
                        ? 'bg-rose-500 text-white animate-pulse'
                        : 'bg-amber-500/20 text-amber-700 dark:text-amber-300 hover:bg-amber-500/30'
                    }`}
                  >
                    {playingAudio === 'kural' ? <Square className="h-3 w-3" /> : <Volume2 className="h-3 w-3" />}
                    <span>{playingAudio === 'kural' ? 'Stop' : 'Recite Couplet'}</span>
                  </button>
                  <span className="text-[11px] font-medium text-[var(--text-secondary)]">
                    Rev. G. U. Pope Literary Translation (1886)
                  </span>
                </div>
              </div>

              {/* Classical Verse Lines */}
              <div className="space-y-1 pl-3.5 border-l-4 border-amber-500 my-3">
                <p className="text-base font-bold text-[var(--text)] tamil-text leading-relaxed">
                  {thirukkuralData.line1}
                </p>
                <p className="text-base font-bold text-[var(--text)] tamil-text leading-relaxed">
                  {thirukkuralData.line2}
                </p>
              </div>

              {/* Literary English Verse */}
              <div className="rounded-2xl bg-[var(--surface)]/90 p-4 border border-amber-500/20 my-3">
                <div className="text-[10px] font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400 mb-1">
                  Classical English Translation
                </div>
                <p className="text-sm font-serif italic text-[var(--text)] leading-relaxed">
                  "{thirukkuralData.english_translation}"
                </p>
              </div>

              {/* Commentary Tabs */}
              <div className="space-y-2 pt-2 border-t border-amber-500/20">
                <div className="flex flex-wrap gap-1.5">
                  {[
                    { id: 'mv', label: 'மு. வரதராசன் உரை' },
                    { id: 'sp', label: 'சாலமன் பாப்பையா உரை' },
                    { id: 'mk', label: 'கலைஞர் உரை' },
                    { id: 'gen', label: 'General Meaning' }
                  ].map((tab) => (
                    <button
                      key={tab.id}
                      type="button"
                      onClick={() => setActiveCommentaryTab(tab.id as any)}
                      className={`rounded-xl px-3 py-1 text-xs font-medium transition ${
                        activeCommentaryTab === tab.id
                          ? 'bg-amber-500 text-white shadow-sm'
                          : 'bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                <div className="rounded-xl bg-[var(--surface)]/60 p-3 text-xs text-[var(--text)] tamil-text leading-relaxed">
                  {activeCommentaryTab === 'mv' && <p>{thirukkuralData.commentaries.mu_varadarajan}</p>}
                  {activeCommentaryTab === 'sp' && <p>{thirukkuralData.commentaries.solomon_pappaiah}</p>}
                  {activeCommentaryTab === 'mk' && <p>{thirukkuralData.commentaries.kalaignar}</p>}
                  {activeCommentaryTab === 'gen' && <p className="italic font-serif">{thirukkuralData.commentaries.general_explanation}</p>}
                </div>
              </div>
            </div>
          )}

          {/* Side by Side Display */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {viewMode !== 'text' && previewUrl && (
              <div className="relative flex flex-col rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-4 shadow-sm">
                <div className="mb-2.5 flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                    Original Document / Photograph
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => setZoom((z) => Math.max(0.5, z - 0.2))}
                      className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg)]"
                      title="Zoom Out"
                    >
                      <ZoomOut className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setZoom((z) => Math.min(2.5, z + 0.2))}
                      className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg)]"
                      title="Zoom In"
                    >
                      <ZoomIn className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setRotation((r) => (r + 90) % 360)}
                      className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg)]"
                      title="Rotate 90°"
                    >
                      <RotateCw className="h-4 w-4" />
                    </button>
                  </div>
                </div>
                <div className="relative flex min-h-[320px] max-h-[460px] flex-1 items-center justify-center overflow-auto rounded-2xl bg-[var(--bg)] p-3">
                  <img
                    src={previewUrl}
                    alt="Uploaded"
                    style={{ transform: `scale(${zoom}) rotate(${rotation}deg)` }}
                    className="max-h-full max-w-full object-contain transition-transform"
                  />
                  {viewMode === 'overlay' && translatedText && (
                    <div className="tamil-text absolute inset-x-4 bottom-4 max-h-48 overflow-y-auto rounded-2xl bg-black/80 p-4 text-xs text-white backdrop-blur-md shadow-xl border border-white/10">
                      <div className="text-[10px] font-bold text-amber-400 uppercase tracking-wider mb-1">Live Translation Overlay</div>
                      {translatedText}
                    </div>
                  )}
                </div>
              </div>
            )}

            <div
              className={`flex flex-col rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-4 shadow-sm ${
                viewMode === 'text' ? 'lg:col-span-2' : ''
              }`}
            >
              <div className="mb-2.5 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                  Extracted Tamil & English Translation
                </span>
                {pipelineTiming?.total_ms && (
                  <span className="text-[11px] font-mono text-[var(--text-secondary)]">
                    Latency: {pipelineTiming.total_ms}ms
                  </span>
                )}
              </div>

              {loading ? (
                <div className="flex flex-1 flex-col items-center justify-center gap-3 py-16 text-sm text-[var(--text-secondary)]">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--primary)]/10 text-[var(--primary)]">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                  <span className="font-medium text-[var(--text)]">Recognizing Tamil text and translating...</span>
                  <span className="text-xs text-[var(--text-secondary)]">Enhancing document • Neural OCR • Couplet intelligence</span>
                </div>
              ) : error ? (
                <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-500">
                  {error}
                </div>
              ) : (
                <div className="flex flex-1 flex-col gap-3">
                  {extractedText && (
                    <div className="rounded-2xl bg-[var(--bg)] p-4 border border-[var(--border)]">
                      <div className="mb-1.5 flex items-center justify-between">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                          Recognized Tamil Text (Unicode)
                        </span>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => playTTS(extractedText, 'ta', 'tamil')}
                            className={`flex items-center gap-1 rounded-lg px-2 py-0.5 text-xs font-medium transition ${
                              playingAudio === 'tamil'
                                ? 'bg-rose-500 text-white animate-pulse'
                                : 'bg-[var(--primary)]/10 text-[var(--primary)] hover:bg-[var(--primary)]/20'
                            }`}
                            title="Listen to Tamil Text"
                          >
                            {playingAudio === 'tamil' ? <Square className="h-3 w-3" /> : <Volume2 className="h-3 w-3" />}
                            <span>{playingAudio === 'tamil' ? 'Stop' : 'Listen'}</span>
                          </button>
                          <span className="text-[10px] rounded bg-[var(--primary)]/10 text-[var(--primary)] px-1.5 py-0.5 font-medium">
                            Tamil
                          </span>
                        </div>
                      </div>
                      <p className="tamil-text whitespace-pre-wrap text-sm text-[var(--text)] leading-relaxed">
                        {extractedText}
                      </p>
                    </div>
                  )}

                  <div className="flex-1 rounded-2xl bg-[var(--surface)] p-4 border border-[var(--border)]">
                    <div className="mb-1.5 flex items-center justify-between">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                        Natural English Translation
                      </span>
                      <div className="flex items-center gap-1.5">
                        {translatedText && (
                          <button
                            type="button"
                            onClick={() => playTTS(translatedText, 'en', 'english')}
                            className={`flex items-center gap-1 rounded-lg px-2 py-0.5 text-xs font-medium transition ${
                              playingAudio === 'english'
                                ? 'bg-rose-500 text-white animate-pulse'
                                : 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/20'
                            }`}
                            title="Listen to English Translation"
                          >
                            {playingAudio === 'english' ? <Square className="h-3 w-3" /> : <Volume2 className="h-3 w-3" />}
                            <span>{playingAudio === 'english' ? 'Stop' : 'Listen'}</span>
                          </button>
                        )}
                        <span className="text-[10px] rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 px-1.5 py-0.5 font-medium">
                          English
                        </span>
                      </div>
                    </div>
                    <p className="whitespace-pre-wrap text-sm text-[var(--text)] leading-relaxed font-sans">
                      {translatedText || 'No text recognized yet.'}
                    </p>
                  </div>
                </div>
              )}

              <OutputActions
                text={translatedText}
                language={targetLanguage}
                onRegenerate={() => file && processFile(file)}
                downloadFilename={`${file.name}-translated.txt`}
              />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
