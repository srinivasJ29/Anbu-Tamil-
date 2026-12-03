import { useEffect, useState } from 'react';
import { X, ShieldCheck, Server } from 'lucide-react';
import { useAppStore } from '../stores/useAppStore';
import { getConfiguredBackendUrl, setConfiguredBackendUrl } from '../api/client';

export function SettingsModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { theme, setTheme } = useAppStore();
  const [serverUrl, setServerUrl] = useState('');
  const [savedNote, setSavedNote] = useState('');

  useEffect(() => {
    if (open) {
      setServerUrl(getConfiguredBackendUrl());
      setSavedNote('');
    }
  }, [open]);

  const handleSaveServerUrl = () => {
    const normalized = setConfiguredBackendUrl(serverUrl);
    setServerUrl(normalized);
    setSavedNote(normalized ? 'Custom backend saved' : 'Standalone mobile mode active');
  };

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && open) onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="settings-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-md rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] p-6 shadow-2xl text-[var(--ink)]">
        <div className="mb-5 flex items-center justify-between border-b border-[var(--mist)] pb-3">
          <h2 id="settings-dialog-title" className="text-base font-bold uppercase tracking-wider text-[var(--ink)]">
            Preferences & Privacy
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close settings"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-[var(--steel)] hover:bg-[var(--mist)]/20 hover:text-[var(--ink)] transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-5 text-sm">
          <div className="flex items-center justify-between py-1">
            <div>
              <p className="font-semibold text-[var(--ink)]">Interface Theme</p>
              <p className="text-xs text-[var(--steel)]">Monochrome High-Contrast Editorial</p>
            </div>
            <select
              value={theme}
              onChange={(e) => setTheme(e.target.value as 'light' | 'dark')}
              className="rounded-xl border border-[var(--mist)] bg-[var(--bg)] px-3 py-1.5 font-medium text-[var(--ink)] outline-none focus:ring-2 focus:ring-[var(--ink)]"
            >
              <option value="light">Light (Noir White)</option>
              <option value="dark">Dark (Deep Ink)</option>
            </select>
          </div>

          <div className="rounded-xl border border-[var(--mist)] bg-[var(--bg)] p-4 text-xs text-[var(--steel)]">
            <div className="mb-2 flex items-center gap-2 font-semibold text-[var(--ink)]">
              <Server className="h-4 w-4 text-[var(--ink)]" />
              <span>Optional Backend Server URL (Mobile / LAN)</span>
            </div>
            <p className="mb-2 leading-relaxed">
              Leave blank for standalone mobile mode, or enter your LAN/cloud FastAPI URL (e.g. http://192.168.1.10:8000) to use full local NLLB-200 &amp; OCR/ASR models.
            </p>
            <div className="flex gap-2">
              <input
                type="url"
                value={serverUrl}
                onChange={(e) => setServerUrl(e.target.value)}
                placeholder="Standalone Auto (or http://192.168.x.x:8000)"
                className="flex-1 rounded-lg border border-[var(--mist)] bg-[var(--card-bg)] px-2.5 py-1.5 text-xs text-[var(--ink)] outline-none focus:ring-1 focus:ring-[var(--ink)]"
              />
              <button
                type="button"
                onClick={handleSaveServerUrl}
                className="rounded-lg bg-[var(--ink)] px-3 py-1.5 text-xs font-semibold text-[var(--bg)] hover:opacity-90"
              >
                Save
              </button>
            </div>
            {savedNote && <p className="mt-1.5 text-[11px] font-semibold text-emerald-500">{savedNote}</p>}
          </div>

          <div className="rounded-xl border border-[var(--mist)] bg-[var(--bg)] p-4 text-xs text-[var(--steel)]">
            <div className="mb-2 flex items-center gap-2 font-semibold text-[var(--ink)]">
              <ShieldCheck className="h-4 w-4 text-[var(--ink)]" />
              <span>Offline-First Privacy Guarantee</span>
            </div>
            <p className="leading-relaxed">
              Anbu Tamil processes Tamil OCR, HWCR character classification, and classical literary translations
              directly via local language and recognition engines. No permanent document data or personal profiles are stored on remote
              clouds.
            </p>
          </div>

          <div className="pt-2">
            <button
              type="button"
              onClick={onClose}
              className="w-full rounded-xl bg-[var(--ink)] py-2.5 text-sm font-semibold text-[var(--bg)] hover:opacity-90 active:scale-[0.99] transition"
            >
              Done
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
