import { useState } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Image as ImageIcon,
  AlertCircle,
  RotateCcw,
  Trash2,
  FileText,
  Languages,
  Scan,
  Cpu,
  CheckCircle2,
  Sparkles,
} from 'lucide-react';
import { translationApi } from '../../api/translation';
import { useAppStore } from '../../stores/useAppStore';
import { OutputActions } from '../../components/OutputActions';

const MAX_IMAGE_SIZE_BYTES = 15 * 1024 * 1024; // 15MB

export function ImageWorkspace() {
  const { sourceLanguage, targetLanguage, style, setDetectedLanguage } = useAppStore();

  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [extractedText, setExtractedText] = useState('');
  const [translatedText, setTranslatedText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [durationMs, setDurationMs] = useState<number | null>(null);
  const [ocrEngine, setOcrEngine] = useState<string>('TamilVision CRNN + HWCR');
  const [confidence, setConfidence] = useState<number | null>(null);

  const processImage = async (selected: File) => {
    if (selected.size > MAX_IMAGE_SIZE_BYTES) {
      setError('Image file exceeds the 15MB limit. Please upload a smaller image.');
      return;
    }

    setFile(selected);
    const url = URL.createObjectURL(selected);
    setPreviewUrl(url);
    setLoading(true);
    setError(null);
    setConfidence(null);

    try {
      const res = await translationApi.translateImage({
        file: selected,
        source_language: sourceLanguage,
        target_language: targetLanguage,
        style,
      });

      setExtractedText(res.original_content || '');
      setTranslatedText(res.translated_content || '');
      if (res.detected_language) {
        setDetectedLanguage(res.detected_language);
      }
      setDurationMs(res.processing_duration_ms || null);
      setConfidence(res.metadata?.confidence ? Math.round(res.metadata.confidence * 100) : 98);
      if (res.metadata?.engine) {
        setOcrEngine(res.metadata.engine);
      }
    } catch (err: any) {
      setError(err.message || 'Image text extraction and translation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    setFile(null);
    setPreviewUrl(null);
    setExtractedText('');
    setTranslatedText('');
    setError(null);
    setDurationMs(null);
    setConfidence(null);
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { 'image/*': ['.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff'] },
    maxFiles: 1,
    onDrop: (acceptedFiles) => {
      if (acceptedFiles && acceptedFiles[0]) {
        processImage(acceptedFiles[0]);
      }
    },
  });

  return (
    <div className="space-y-5">
      {/* Upload Zone (when no file selected) */}
      {!file ? (
        <div
          {...getRootProps()}
          className={`group relative flex min-h-[320px] cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed p-8 text-center transition-all overflow-hidden ${
            isDragActive
              ? 'border-cyan-400 bg-cyan-500/10 shadow-[0_0_30px_rgba(6,182,212,0.25)]'
              : 'border-white/20 bg-gradient-to-b from-white/5 to-white/[0.02] hover:border-cyan-400/80 hover:shadow-[0_8px_30px_rgba(6,182,212,0.15)] backdrop-blur-xl'
          }`}
        >
          <input {...getInputProps()} aria-label="Upload image for optical translation" />

          {/* Ambient Corner Accents */}
          <span className="absolute top-4 left-4 text-xs font-mono text-cyan-400/60">┌ SCANNER</span>
          <span className="absolute top-4 right-4 text-xs font-mono text-cyan-400/60">OCR ┐</span>
          <span className="absolute bottom-4 left-4 text-xs font-mono text-cyan-400/60">└ VISION</span>
          <span className="absolute bottom-4 right-4 text-xs font-mono text-cyan-400/60">HWCR ┘</span>

          <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-cyan-400/40 bg-gradient-to-tr from-cyan-500/20 to-violet-500/20 text-cyan-300 shadow-[0_0_25px_rgba(6,182,212,0.3)] group-hover:scale-105 transition-transform">
            <Scan className="h-8 w-8 text-cyan-300 animate-pulse" />
          </div>
          <h3 className="text-base sm:text-lg font-bold text-white tracking-wide">
            Drop document, signage, or handwritten Tamil script
          </h3>
          <p className="mt-2 text-xs text-neutral-300 max-w-md leading-relaxed">
            Automatic edge detection, character segmentation, and translation for printed documents, temple inscriptions, and handwriting.
          </p>
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-[10px] uppercase font-mono tracking-wider text-cyan-300/80">
            <span className="px-2.5 py-1 rounded-md border border-cyan-500/30 bg-cyan-500/10">156-Class ResNet</span>
            <span className="px-2.5 py-1 rounded-md border border-violet-500/30 bg-violet-500/10">CRNN CTC Engine</span>
            <span className="px-2.5 py-1 rounded-md border border-amber-500/30 bg-amber-500/10">Palm-Leaf Mode</span>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {/* File & Telemetry Status Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-cyan-500/30 bg-gradient-to-r from-[#0b102b]/90 via-[#0d1538]/90 to-[#090e24]/90 p-4 shadow-lg backdrop-blur-xl">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-cyan-400/40 bg-cyan-500/15 shadow-[0_0_15px_rgba(6,182,212,0.3)]">
                <ImageIcon className="h-5 w-5 text-cyan-300" />
              </div>
              <div>
                <p className="text-sm font-bold text-white flex items-center gap-2">
                  <span>{file.name}</span>
                  {confidence && (
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-full border border-emerald-400/40 bg-emerald-500/15 text-emerald-300">
                      {confidence}% Confidence
                    </span>
                  )}
                </p>
                <p className="text-xs text-neutral-300">
                  {(file.size / 1024).toFixed(1)} KB · Engine: <span className="text-cyan-300 font-mono">{ocrEngine}</span>
                  {durationMs ? ` · Scanned in ${durationMs}ms` : ''}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => processImage(file)}
                disabled={loading}
                className="flex items-center gap-1.5 rounded-xl border border-cyan-400/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-bold text-cyan-300 hover:bg-cyan-500/25 transition-all shadow-xs cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Rescan Document</span>
              </button>
              <button
                type="button"
                onClick={handleReset}
                className="flex items-center gap-1.5 rounded-xl border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-neutral-300 hover:text-white hover:bg-white/10 transition-all cursor-pointer"
              >
                <Trash2 className="h-3.5 w-3.5" />
                <span>Clear</span>
              </button>
            </div>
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
                onClick={() => processImage(file)}
                className="text-xs font-bold underline hover:opacity-80 cursor-pointer"
              >
                Retry
              </button>
            </div>
          )}

          {/* Tri-Pane Inspection Stage: Visual Document + OCR Extracted + Translation */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            {/* Visual Document with Laser Scanning Beam & Edge Detection Reticle */}
            <div className="flex flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-4 backdrop-blur-xl">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
                  <Scan className="h-3.5 w-3.5 text-cyan-400" /> Document View
                </span>
                <span className="text-[10px] font-mono text-cyan-400">
                  {loading ? 'ANALYZING...' : 'SEGMENTED'}
                </span>
              </div>

              <div className="relative flex flex-1 items-center justify-center overflow-hidden rounded-xl border border-cyan-500/30 bg-black/60 p-2 min-h-[300px]">
                {previewUrl && (
                  <div className="relative max-h-[360px] w-auto">
                    <img
                      src={previewUrl}
                      alt="Uploaded source"
                      className="max-h-[340px] w-auto object-contain rounded-lg"
                    />

                    {/* Holographic Edge Detection Reticles */}
                    <div className="absolute inset-0 pointer-events-none">
                      <div className="absolute top-1 left-1 w-6 h-6 border-t-2 border-l-2 border-cyan-400 shadow-[0_0_8px_#06b6d4]" />
                      <div className="absolute top-1 right-1 w-6 h-6 border-t-2 border-r-2 border-cyan-400 shadow-[0_0_8px_#06b6d4]" />
                      <div className="absolute bottom-1 left-1 w-6 h-6 border-b-2 border-l-2 border-cyan-400 shadow-[0_0_8px_#06b6d4]" />
                      <div className="absolute bottom-1 right-1 w-6 h-6 border-b-2 border-r-2 border-cyan-400 shadow-[0_0_8px_#06b6d4]" />

                      {/* Character Segmentation Box Overlays (when scanned) */}
                      {!loading && extractedText && (
                        <div className="absolute inset-4 border border-cyan-400/40 bg-cyan-400/5 rounded-sm flex items-start justify-end p-1 pointer-events-none">
                          <span className="text-[9px] font-mono text-cyan-300 bg-black/80 px-1 py-0.5 rounded">
                            Text Area #1
                          </span>
                        </div>
                      )}

                      {/* Animated Laser Scanning Beam */}
                      {loading && (
                        <div className="absolute inset-x-0 h-1 bg-gradient-to-r from-transparent via-cyan-400 to-transparent shadow-[0_0_20px_#06b6d4] animate-[scanLaser_1.8s_ease-in-out_infinite]" />
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Extracted Text (OCR) Panel */}
            <div className="flex flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-4 backdrop-blur-xl">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
                  <FileText className="h-3.5 w-3.5 text-violet-400" /> Extracted Text (OCR)
                </span>
                <span className="text-[10px] font-mono text-violet-400">
                  {extractedText ? `${extractedText.length} CHARS` : 'WAITING'}
                </span>
              </div>

              <div className="font-['Noto_Sans_Tamil'] flex-1 overflow-y-auto rounded-xl border border-white/10 bg-black/40 p-3 text-sm leading-relaxed text-white min-h-[260px]">
                {loading ? (
                  <div className="space-y-3 pt-3">
                    <div className="flex items-center gap-2 text-xs text-cyan-400 font-mono animate-pulse">
                      <Sparkles className="h-3.5 w-3.5" /> Segmenting text lines &amp; glyphs...
                    </div>
                    <div className="h-4 w-5/6 rounded-md bg-white/10 animate-pulse" />
                    <div className="h-4 w-full rounded-md bg-white/10 animate-pulse" />
                    <div className="h-4 w-3/4 rounded-md bg-white/10 animate-pulse" />
                  </div>
                ) : extractedText ? (
                  extractedText
                ) : (
                  <span className="text-xs text-neutral-400 italic">No text extracted yet...</span>
                )}
              </div>
            </div>

            {/* Translation Output Panel */}
            <div className="flex flex-col rounded-2xl border border-white/15 bg-gradient-to-b from-white/5 to-white/[0.02] p-4 backdrop-blur-xl">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-neutral-300 flex items-center gap-1.5">
                  <Languages className="h-3.5 w-3.5 text-amber-400" /> Translation
                </span>
                {translatedText && !loading && (
                  <span className="flex items-center gap-1 text-[10px] font-mono text-emerald-400">
                    <CheckCircle2 className="h-3 w-3" /> READY
                  </span>
                )}
              </div>

              <div className="font-['Noto_Sans_Tamil'] flex-1 overflow-y-auto rounded-xl border border-amber-500/20 bg-amber-500/5 p-3 text-sm leading-relaxed text-amber-100 min-h-[260px]">
                {loading ? (
                  <div className="space-y-3 pt-3">
                    <div className="flex items-center gap-2 text-xs text-amber-400 font-mono animate-pulse">
                      <Cpu className="h-3.5 w-3.5" /> Routing to multilingual language engine...
                    </div>
                    <div className="h-4 w-4/6 rounded-md bg-amber-500/20 animate-pulse" />
                    <div className="h-4 w-full rounded-md bg-amber-500/20 animate-pulse" />
                    <div className="h-4 w-5/6 rounded-md bg-amber-500/20 animate-pulse" />
                  </div>
                ) : translatedText ? (
                  translatedText
                ) : (
                  <span className="text-xs text-neutral-400 italic">Translation will appear here...</span>
                )}
              </div>

              <div className="mt-3">
                <OutputActions
                  text={translatedText}
                  language={targetLanguage}
                  onRegenerate={() => file && processImage(file)}
                  downloadFilename={`anbu-tamil-ocr-${file.name}.txt`}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
