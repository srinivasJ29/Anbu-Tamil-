import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { InputMode, TranslationStyle } from '../api/types';

interface AppState {
  appName: string;
  theme: 'light' | 'dark';
  activeMode: InputMode;
  sourceLanguage: string;
  targetLanguage: string;
  detectedLanguage: string | null;
  style: TranslationStyle;
  recentLanguages: string[];
  favoriteLanguages: string[];
  isOffline: boolean;

  setTheme: (theme: 'light' | 'dark') => void;
  toggleTheme: () => void;
  setActiveMode: (mode: InputMode) => void;
  setSourceLanguage: (code: string) => void;
  setTargetLanguage: (code: string) => void;
  setDetectedLanguage: (code: string | null) => void;
  swapLanguages: () => void;
  setStyle: (style: TranslationStyle) => void;
  toggleFavoriteLanguage: (code: string) => void;
  setIsOffline: (offline: boolean) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      appName: 'Tamil Mandram',
      theme: 'light',
      activeMode: 'text',
      sourceLanguage: 'auto',
      targetLanguage: 'en',
      detectedLanguage: null,
      style: 'Natural',
      recentLanguages: ['ta', 'en', 'hi'],
      favoriteLanguages: ['ta', 'en'],
      isOffline: typeof navigator !== 'undefined' ? !navigator.onLine : false,

      setTheme: (theme) => {
        if (theme === 'dark') {
          document.documentElement.classList.add('dark');
        } else {
          document.documentElement.classList.remove('dark');
        }
        set({ theme });
      },
      toggleTheme: () => {
        const next = get().theme === 'light' ? 'dark' : 'light';
        get().setTheme(next);
      },
      setActiveMode: (activeMode) => set({ activeMode }),
      setSourceLanguage: (code) =>
        set((state) => ({
          sourceLanguage: code,
          detectedLanguage: code === 'auto' ? state.detectedLanguage : null,
          recentLanguages:
            code !== 'auto'
              ? [code, ...state.recentLanguages.filter((c) => c !== code)].slice(0, 5)
              : state.recentLanguages,
        })),
      setTargetLanguage: (code) =>
        set((state) => ({
          targetLanguage: code,
          recentLanguages: [code, ...state.recentLanguages.filter((c) => c !== code)].slice(0, 5),
        })),
      setDetectedLanguage: (detectedLanguage) => set({ detectedLanguage }),
      swapLanguages: () => {
        const { sourceLanguage, targetLanguage, detectedLanguage } = get();
        const effectiveSource = sourceLanguage === 'auto' ? detectedLanguage : sourceLanguage;
        if (!effectiveSource || effectiveSource === targetLanguage) return;
        set({
          sourceLanguage: targetLanguage,
          targetLanguage: effectiveSource,
          detectedLanguage: null,
        });
      },
      setStyle: (style) => set({ style }),
      toggleFavoriteLanguage: (code) =>
        set((state) => ({
          favoriteLanguages: state.favoriteLanguages.includes(code)
            ? state.favoriteLanguages.filter((c) => c !== code)
            : [...state.favoriteLanguages, code],
        })),
      setIsOffline: (isOffline) => set({ isOffline }),
    }),
    {
      name: 'mozhi-ai-store',
      partialize: (state) => ({
        theme: state.theme,
        activeMode: state.activeMode,
        sourceLanguage: state.sourceLanguage,
        targetLanguage: state.targetLanguage,
        style: state.style,
        recentLanguages: state.recentLanguages,
        favoriteLanguages: state.favoriteLanguages,
      }),
    }
  )
);
