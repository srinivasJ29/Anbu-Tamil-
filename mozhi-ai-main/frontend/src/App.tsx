import { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { Header } from './components/Header';
import { SettingsModal } from './components/Modals';
import { TelemetryModal } from './components/TelemetryModal';
import { CommandPalette } from './components/CommandPalette';
import { WorkspacePage } from './pages/WorkspacePage';
import { useAppStore } from './stores/useAppStore';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export default function App() {
  const { theme, setIsOffline } = useAppStore();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [telemetryOpen, setTelemetryOpen] = useState(false);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);

  // Sync theme class to document root
  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [theme]);

  // Online / Offline network status listener
  useEffect(() => {
    const handleOnline = () => setIsOffline(false);
    const handleOffline = () => setIsOffline(true);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    // Initial check
    setIsOffline(!navigator.onLine);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [setIsOffline]);

  // Global Ctrl+K / Cmd+K listener for Command Palette
  useEffect(() => {
    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCommandPaletteOpen((prev) => !prev);
      }
    };

    window.addEventListener('keydown', handleGlobalKeyDown);
    return () => window.removeEventListener('keydown', handleGlobalKeyDown);
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="relative min-h-screen bg-[var(--bg)] text-[var(--ink)] antialiased transition-colors">
          {/* Header */}
          <Header
            onOpenSettings={() => setSettingsOpen(true)}
            onOpenTelemetry={() => setTelemetryOpen(true)}
            onOpenCommandPalette={() => setCommandPaletteOpen(true)}
          />

          {/* Main Routing */}
          <Routes>
            <Route path="/" element={<WorkspacePage />} />
            <Route path="/live" element={<WorkspacePage forceMode="live" />} />
            {/* Fallback route to avoid 404s */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>

          {/* Modals */}
          <SettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
          <TelemetryModal isOpen={telemetryOpen} onClose={() => setTelemetryOpen(false)} />
          <CommandPalette
            isOpen={commandPaletteOpen}
            onClose={() => setCommandPaletteOpen(false)}
            onOpenSettings={() => setSettingsOpen(true)}
            onOpenTelemetry={() => setTelemetryOpen(true)}
          />

          {/* Minimalist Monochrome Toast Notifications */}
          <Toaster
            position="bottom-right"
            theme={theme === 'dark' ? 'dark' : 'light'}
            toastOptions={{
              className: 'rounded-xl border border-[var(--mist)] bg-[var(--card-bg)] text-[var(--ink)] shadow-md',
            }}
          />
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
