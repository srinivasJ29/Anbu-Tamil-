import React, { useEffect, useState, useMemo } from 'react';
import {
  Search,
  Type,
  Image as ImageIcon,
  FileAudio,
  Mic,
  Moon,
  Sun,
  Activity,
  Sliders,
  Check,
  Languages,
} from 'lucide-react';
import { useAppStore } from '../stores/useAppStore';
import type { TranslationStyle } from '../types/translation';

interface CommandItem {
  id: string;
  category: 'Mode' | 'Style' | 'Action' | 'Language';
  label: string;
  sublabel?: string;
  icon: React.ComponentType<{ className?: string }>;
  action: () => void;
  active?: boolean;
}

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onOpenSettings: () => void;
  onOpenTelemetry: () => void;
}

export function CommandPalette({
  isOpen,
  onClose,
  onOpenSettings,
  onOpenTelemetry,
}: CommandPaletteProps) {
  const {
    activeMode,
    setActiveMode,
    style,
    setStyle,
    theme,
    setTheme,
    sourceLanguage,
    setSourceLanguage,
    targetLanguage,
    setTargetLanguage,
  } = useAppStore();

  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);

  // Define commands
  const commands: CommandItem[] = useMemo(() => {
    return [
      // Modes
      {
        id: 'mode-text',
        category: 'Mode',
        label: 'Switch to Text Translator',
        sublabel: 'Default text translation with instant preview',
        icon: Type,
        active: activeMode === 'text',
        action: () => {
          setActiveMode('text');
          onClose();
        },
      },
      {
        id: 'mode-image',
        category: 'Mode',
        label: 'Switch to Image Translator (OCR)',
        sublabel: 'Extract and translate text from photos and signs',
        icon: ImageIcon,
        active: activeMode === 'image',
        action: () => {
          setActiveMode('image');
          onClose();
        },
      },
      {
        id: 'mode-audio',
        category: 'Mode',
        label: 'Switch to Audio Translator',
        sublabel: 'Speech recognition and translation with subtitles',
        icon: FileAudio,
        active: activeMode === 'audio',
        action: () => {
          setActiveMode('audio');
          onClose();
        },
      },
      {
        id: 'mode-live',
        category: 'Mode',
        label: 'Switch to Live Translator',
        sublabel: 'Real-time conversational streaming',
        icon: Mic,
        active: activeMode === 'live',
        action: () => {
          setActiveMode('live');
          onClose();
        },
      },

      // Styles / Tone
      ...(['Natural', 'Literal', 'Professional', 'Casual', 'Academic', 'Simplified'] as TranslationStyle[]).map(
        (s) => ({
          id: `style-${s.toLowerCase()}`,
          category: 'Style' as const,
          label: `Tone: ${s}`,
          sublabel: `Apply ${s} translation style`,
          icon: Sliders,
          active: style === s,
          action: () => {
            setStyle(s);
            onClose();
          },
        })
      ),

      // Quick Language Presets
      {
        id: 'lang-ta-en',
        category: 'Language',
        label: 'Pair: Tamil → English',
        sublabel: 'Source: Tamil (தமிழ்), Target: English',
        icon: Languages,
        active: sourceLanguage === 'ta' && targetLanguage === 'en',
        action: () => {
          setSourceLanguage('ta');
          setTargetLanguage('en');
          onClose();
        },
      },
      {
        id: 'lang-en-ta',
        category: 'Language',
        label: 'Pair: English → Tamil',
        sublabel: 'Source: English, Target: Tamil (தமிழ்)',
        icon: Languages,
        active: sourceLanguage === 'en' && targetLanguage === 'ta',
        action: () => {
          setSourceLanguage('en');
          setTargetLanguage('ta');
          onClose();
        },
      },
      {
        id: 'lang-auto-ta',
        category: 'Language',
        label: 'Pair: Auto Detect → Tamil',
        sublabel: 'Detect language automatically, translate to Tamil',
        icon: Languages,
        active: sourceLanguage === 'auto' && targetLanguage === 'ta',
        action: () => {
          setSourceLanguage('auto');
          setTargetLanguage('ta');
          onClose();
        },
      },

      // Theme toggle
      {
        id: 'action-theme',
        category: 'Action',
        label: theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode',
        sublabel: 'Toggle Monochrome Noir theme appearance',
        icon: theme === 'dark' ? Sun : Moon,
        action: () => {
          setTheme(theme === 'dark' ? 'light' : 'dark');
          onClose();
        },
      },

      // Telemetry
      {
        id: 'action-telemetry',
        category: 'Action',
        label: 'Open System Telemetry',
        sublabel: 'Live latency, hardware specs, and inference health',
        icon: Activity,
        action: () => {
          onClose();
          onOpenTelemetry();
        },
      },

      // Settings
      {
        id: 'action-settings',
        category: 'Action',
        label: 'Open Settings',
        sublabel: 'Configure keyboard shortcuts, API endpoints, and display',
        icon: Sliders,
        action: () => {
          onClose();
          onOpenSettings();
        },
      },
    ];
  }, [
    activeMode,
    setActiveMode,
    style,
    setStyle,
    theme,
    setTheme,
    sourceLanguage,
    setSourceLanguage,
    targetLanguage,
    setTargetLanguage,
    onClose,
    onOpenSettings,
    onOpenTelemetry,
  ]);

  // Filter commands by search query
  const filtered = useMemo(() => {
    if (!query.trim()) return commands;
    const lower = query.toLowerCase();
    return commands.filter(
      (c) =>
        c.label.toLowerCase().includes(lower) ||
        (c.sublabel && c.sublabel.toLowerCase().includes(lower)) ||
        c.category.toLowerCase().includes(lower)
    );
  }, [commands, query]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  // Handle keyboard navigation
  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedIndex((prev) => (prev + 1) % (filtered.length || 1));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedIndex((prev) => (prev - 1 + filtered.length) % (filtered.length || 1));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (filtered[selectedIndex]) {
          filtered[selectedIndex].action();
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, filtered, selectedIndex, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 p-4 sm:pt-28">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Modal Dialog */}
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Command Palette"
        className="relative z-10 w-full max-w-xl overflow-hidden rounded-2xl border border-[var(--mist)] bg-[var(--card-bg)] shadow-2xl transition-all"
      >
        {/* Search Input Bar */}
        <div className="flex items-center gap-3 border-b border-[var(--mist)] px-4 py-3.5">
          <Search className="h-5 w-5 shrink-0 text-[var(--steel)]" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Type a command or search (e.g., text, dark, tamil)..."
            className="w-full bg-transparent text-sm font-medium text-[var(--ink)] outline-none placeholder:text-[var(--steel)]/50"
          />
          <kbd className="rounded border border-[var(--mist)] px-2 py-0.5 text-[10px] font-mono text-[var(--steel)]">
            ESC
          </kbd>
        </div>

        {/* Command List */}
        <div className="max-h-80 overflow-y-auto p-2">
          {filtered.length === 0 ? (
            <div className="py-8 text-center text-xs text-[var(--steel)]">
              No matching commands found.
            </div>
          ) : (
            filtered.map((item, index) => {
              const Icon = item.icon;
              const isSelected = index === selectedIndex;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={item.action}
                  onMouseEnter={() => setSelectedIndex(index)}
                  className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left text-xs transition-colors ${
                    isSelected
                      ? 'bg-[var(--ink)] text-[var(--bg)]'
                      : 'text-[var(--ink)] hover:bg-[var(--surface-raised)]'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={`flex h-8 w-8 items-center justify-center rounded-lg border ${
                        isSelected
                          ? 'border-[var(--bg)]/20 bg-[var(--bg)]/10 text-[var(--bg)]'
                          : 'border-[var(--mist)] bg-[var(--surface-raised)] text-[var(--ink)]'
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                    </div>
                    <div>
                      <p className="font-semibold">{item.label}</p>
                      {item.sublabel && (
                        <p
                          className={`text-[11px] ${
                            isSelected ? 'text-[var(--bg)]/70' : 'text-[var(--steel)]'
                          }`}
                        >
                          {item.sublabel}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-mono uppercase ${
                        isSelected
                          ? 'bg-[var(--bg)]/20 text-[var(--bg)]'
                          : 'bg-[var(--mist)] text-[var(--steel)]'
                      }`}
                    >
                      {item.category}
                    </span>
                    {item.active && <Check className="h-4 w-4" />}
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Footer shortcuts */}
        <div className="flex items-center justify-between border-t border-[var(--mist)] bg-[var(--surface-raised)] px-4 py-2 text-[11px] text-[var(--steel)]">
          <span>Navigate with ↑ ↓, press Enter to select</span>
          <span className="font-mono">Tamil Mandram Command Hub</span>
        </div>
      </div>
    </div>
  );
}
