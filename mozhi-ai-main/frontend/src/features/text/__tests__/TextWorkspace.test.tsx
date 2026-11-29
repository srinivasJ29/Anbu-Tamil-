import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { TextWorkspace } from '../TextWorkspace';
import { translationApi } from '../../../api/translation';

// Mock translationApi
vi.mock('../../../api/translation', () => ({
  translationApi: {
    translateText: vi.fn(),
  },
}));

describe('TextWorkspace Component', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders input and output dual panels with placeholder and ready status', () => {
    render(<TextWorkspace />);

    expect(screen.getByText(/INPUT TEXT/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /TRANSLATION/i })).toBeInTheDocument();
    expect(screen.getByText(/Ready/i)).toBeInTheDocument();
    expect(screen.getByText(/Your translation appears here/i)).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText(/Type or paste text in Tamil, Tanglish, English/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Supports Tamil script & Tanglish/i)).toBeInTheDocument();
  });

  it('updates character and word count as user types', () => {
    render(<TextWorkspace />);

    const textarea = screen.getByPlaceholderText(/Type or paste text in Tamil, Tanglish, English/i);
    fireEvent.change(textarea, { target: { value: 'வணக்கம் உலகம்' } });

    expect(screen.getByText(/13 chars · 2 words/i)).toBeInTheDocument();
  });

  it('renders all translation style tone chips', () => {
    render(<TextWorkspace />);

    const styles = ['Natural', 'Literal', 'Professional', 'Casual', 'Academic', 'Simplified'];
    styles.forEach((style) => {
      expect(screen.getByRole('button', { name: style })).toBeInTheDocument();
    });
  });

  it('triggers translation on button click when text is present', async () => {
    (translationApi.translateText as any).mockResolvedValueOnce({
      translated_content: 'Hello World',
      detected_language: 'ta',
      processing_duration_ms: 120,
    });

    render(<TextWorkspace />);

    const textarea = screen.getByPlaceholderText(/Type or paste text in Tamil, Tanglish, English/i);
    fireEvent.change(textarea, { target: { value: 'வணக்கம்' } });

    const translateBtn = screen.getByRole('button', { name: /Translate/i });
    await act(async () => {
      fireEvent.click(translateBtn);
    });

    expect(translationApi.translateText).toHaveBeenCalledWith(
      expect.objectContaining({
        text: 'வணக்கம்',
      })
    );
  });
});
