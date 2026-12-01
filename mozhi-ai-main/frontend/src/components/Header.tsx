import { Activity, Moon, Sun, Settings, Type, Image as ImageIcon, FileAudio, Mic } from 'lucide-react';
import { useAppStore } from '../stores/useAppStore';
import type { InputMode } from '../api/types';

interface HeaderProps {
  onOpenSettings: () => void;
  onOpenTelemetry: () => void;
  onOpenCommandPalette?: () => void;
}

const MODES: { id: InputMode; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'text', label: 'Text', icon: Type },
  { id: 'image', label: 'Image', icon: ImageIcon },
  { id: 'audio', label: 'Audio', icon: FileAudio },
  { id: 'live', label: 'Live', icon: Mic },
];

export function Header({ onOpenSettings, onOpenTelemetry, onOpenCommandPalette }: HeaderProps) {
  const { appName, theme, toggleTheme, activeMode, setActiveMode } = useAppStore();

  return (
    <header className="sticky top-0 z-40 w-full border-b border-[var(--mist)] bg-[var(--bg)]/90 backdrop-blur-md transition-colors">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Left: Brand Logo in Ink Rounded Badge + Wordmark */}
        <div className="flex items-center gap-3">
          <div
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#111111] p-1 shadow-sm ring-1 ring-white/15"
            title="Anbu Tamil (அன்பு தமிழ்) · TamilVision"
          >
            <picture>
              <source srcSet="/brand-logo.jpg" type="image/jpeg" />
              <img
                src="/brand-logo.jpg"
                alt="Anbu Tamil Emblem"
                width={36}
                height={36}
                className="h-9 w-9 object-cover rounded-lg"
              />
            </picture>
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <strong className="text-base font-bold tracking-tight text-[var(--ink)] block leading-tight">
                {appName || 'Anbu Tamil'}
              </strong>
              <span className="text-xs font-semibold text-amber-600 dark:text-amber-400">
                · TamilVision
              </span>
            </div>
            <small className="text-[10px] uppercase tracking-widest text-[var(--steel)] font-semibold block">
              TAMIL-FIRST LANGUAGE PLATFORM
            </small>
          </div>
        </div>

        {/* Center: Unified Mode Switcher (Desktop) */}
        <nav
          aria-label="Translation modes"
          className="hidden md:flex items-center rounded-full border border-[var(--mist)] bg-[var(--card-bg)] p-1 shadow-sm"
        >
          {MODES.map((m) => {
            const Icon = m.icon;
            const active = activeMode === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setActiveMode(m.id)}
                className={`flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-bold tracking-wide transition-all ${
                  active
                    ? 'bg-gradient-to-r from-amber-500 to-orange-600 text-white shadow-sm shadow-orange-500/25'
                    : 'text-[var(--steel)] hover:text-amber-600 hover:bg-amber-500/10'
                }`}
                aria-pressed={active}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{m.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Right: Telemetry Chip, Command Palette Trigger, Theme Toggle, Settings */}
        <div className="flex items-center gap-2">
          {/* Command Palette Trigger */}
          {onOpenCommandPalette && (
            <button
              onClick={onOpenCommandPalette}
              className="hidden lg:flex items-center gap-1.5 rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--steel)] hover:text-[var(--ink)] hover:border-[var(--ink)] transition-colors"
              title="Command Palette (Ctrl+K)"
              aria-label="Open command palette"
            >
              <span>Search</span>
              <kbd className="rounded border border-[var(--mist)] bg-[var(--bg)] px-1 py-0.5 text-[10px] font-mono text-[var(--steel)]">
                ⌘K
              </kbd>
            </button>
          )}

          {/* Telemetry Indicator Chip */}
          <button
            onClick={onOpenTelemetry}
            className="flex items-center gap-1.5 rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] px-3 py-1.5 text-xs font-semibold text-[var(--ink)] hover:border-[var(--ink)] transition-colors shadow-xs"
            title="System Telemetry & Prometheus Metrics"
            aria-label="View system telemetry"
          >
            <Activity className="h-3.5 w-3.5 text-[var(--ink)]" />
            <span className="hidden sm:inline">Telemetry</span>
          </button>

          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            aria-label="Toggle dark/light theme"
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--ink)] transition-colors hover:border-[var(--ink)]"
          >
            {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
          </button>

          {/* Settings */}
          <button
            onClick={onOpenSettings}
            aria-label="Settings"
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--ink)] transition-colors hover:border-[var(--ink)]"
          >
            <Settings className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Mobile Bottom Navigation Bar */}
      <div className="md:hidden border-t border-[var(--mist)] bg-[var(--card-bg)] px-3 py-1.5 flex items-center justify-around">
        {MODES.map((m) => {
          const Icon = m.icon;
          const active = activeMode === m.id;
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => setActiveMode(m.id)}
              className={`flex flex-col items-center gap-0.5 py-1 px-3 text-[11px] font-semibold transition-colors ${
                active ? 'text-[var(--ink)]' : 'text-[var(--steel)]'
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{m.label}</span>
            </button>
          );
        })}
      </div>
    </header>
  );
}
