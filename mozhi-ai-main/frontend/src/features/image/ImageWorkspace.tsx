import { useState } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Image as ImageIcon,
  AlertCircle,
  RotateCcw,
  Trash2,
  FileText,
  Languages,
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

  const processImage = async (selected: File) => {
    // Edge case: Image size validation
    if (selected.size > MAX_IMAGE_SIZE_BYTES) {
      setError('Image file exceeds the 15MB limit. Please upload a smaller image.');
      return;
    }

    setFile(selected);
    const url = URL.createObjectURL(selected);
    setPreviewUrl(url);
    setLoading(true);
    setError(null);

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
    <div className="space-y-4">
      {/* Upload Zone (when no file selected) */}
      {!file ? (
        <div
          {...getRootProps()}
          className={`flex min-h-[300px] cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-all ${
            isDragActive
              ? 'border-[var(--ink)] bg-[var(--surface-raised)]'
              : 'border-[var(--mist)] bg-[var(--card-bg)] hover:border-[var(--ink)] hover:shadow-sm'
          }`}
        >
          <input {...getInputProps()} aria-label="Upload image for translation" />
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-[var(--mist)] bg-[var(--surface-raised)]">
            <ImageIcon className="h-6 w-6 text-[var(--ink)]" />
          </div>
          <h3 className="text-base font-semibold text-[var(--ink)]">
            Drag and drop an image, or click to browse
          </h3>
          <p className="mt-1 text-xs text-[var(--steel)] max-w-md">
            Supports PNG, JPG, WEBP, BMP, TIFF up to 15MB. Scans printed, handwritten, or digital Tamil & multilingual signage and documents.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {/* File bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)]">
                <ImageIcon className="h-5 w-5 text-[var(--ink)]" />
              </div>
              <div>
                <p className="text-sm font-semibold text-[var(--ink)]">{file.name}</p>
                <p className="text-xs text-[var(--steel)]">
                  {(file.size / 1024).toFixed(1)} KB {durationMs ? `· Processed in ${durationMs}ms` : ''}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => processImage(file)}
                disabled={loading}
                className="btn-secondary flex items-center gap-1.5 py-1.5 text-xs font-semibold"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>Rerun OCR</span>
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

          {/* Error Banner */}
          {error && (
            <div className="monochrome-error-box flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 text-[var(--ink)]" />
                <span className="text-xs font-medium">{error}</span>
              </div>
              <button
                type="button"
                onClick={() => processImage(file)}
                className="text-xs font-bold underline hover:opacity-80"
              >
                Retry
              </button>
            </div>
          )}

          {/* Results: Image Preview + Extracted OCR + Translation */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            {/* Image Preview */}
            <div className="flex flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-4">
              <span className="mb-2 text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                Original Image
              </span>
              <div className="flex flex-1 items-center justify-center overflow-hidden rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-2">
                {previewUrl && (
                  <img
                    src={previewUrl}
                    alt="Uploaded source"
                    className="max-h-[360px] w-auto object-contain rounded-lg"
                  />
                )}
              </div>
            </div>

            {/* Extracted Text Panel */}
            <div className="flex flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-4">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                  Detected Content (OCR)
                </span>
                <FileText className="h-4 w-4 text-[var(--steel)]" />
              </div>
              <div className="tamil-text flex-1 overflow-y-auto rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-3 text-sm leading-relaxed text-[var(--ink)]">
                {loading ? (
                  <div className="space-y-3 pt-2">
                    <div className="skeleton-shimmer h-4 w-5/6 rounded-md" />
                    <div className="skeleton-shimmer h-4 w-full rounded-md" />
                    <div className="skeleton-shimmer h-4 w-3/4 rounded-md" />
                  </div>
                ) : extractedText ? (
                  extractedText
                ) : (
                  <span className="text-xs text-[var(--steel)]/60">No text detected yet...</span>
                )}
              </div>
            </div>

            {/* Translation Output Panel */}
            <div className="flex flex-col rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-4">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[var(--steel)]">
                  Translation
                </span>
                <Languages className="h-4 w-4 text-[var(--steel)]" />
              </div>
              <div className="tamil-text flex-1 overflow-y-auto rounded-xl border border-[var(--mist)] bg-[var(--surface-raised)] p-3 text-sm leading-relaxed text-[var(--ink)]">
                {loading ? (
                  <div className="space-y-3 pt-2">
                    <div className="skeleton-shimmer h-4 w-4/6 rounded-md" />
                    <div className="skeleton-shimmer h-4 w-full rounded-md" />
                    <div className="skeleton-shimmer h-4 w-5/6 rounded-md" />
                  </div>
                ) : translatedText ? (
                  translatedText
                ) : (
                  <span className="text-xs text-[var(--steel)]/60">Translation will appear here...</span>
                )}
              </div>

              <div className="mt-3">
                <OutputActions
                  text={translatedText}
                  language={targetLanguage}
                  onRegenerate={() => file && processImage(file)}
                  downloadFilename={`mozhi-ocr-${file.name}.txt`}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
