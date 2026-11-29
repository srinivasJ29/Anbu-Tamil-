import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { Header } from '../Header';

describe('Header Component', () => {
  it('renders Anbu Tamil brand emblem and product wordmark', () => {
    render(
      <Header
        onOpenSettings={vi.fn()}
        onOpenTelemetry={vi.fn()}
        onOpenCommandPalette={vi.fn()}
      />
    );

    expect(screen.getByAltText(/Anbu Tamil Emblem/i)).toBeInTheDocument();
    expect(screen.getByText(/Mozhi AI|Tamil Mandram/i)).toBeInTheDocument();
  });

  it('renders unified mode switcher with Text, Image, Audio, and Live', () => {
    render(
      <Header
        onOpenSettings={vi.fn()}
        onOpenTelemetry={vi.fn()}
        onOpenCommandPalette={vi.fn()}
      />
    );

    const textBtns = screen.getAllByRole('button', { name: /Text/i });
    expect(textBtns.length).toBeGreaterThanOrEqual(1);

    const imageBtns = screen.getAllByRole('button', { name: /Image/i });
    expect(imageBtns.length).toBeGreaterThanOrEqual(1);

    const audioBtns = screen.getAllByRole('button', { name: /Audio/i });
    expect(audioBtns.length).toBeGreaterThanOrEqual(1);

    const liveBtns = screen.getAllByRole('button', { name: /Live/i });
    expect(liveBtns.length).toBeGreaterThanOrEqual(1);
  });

  it('triggers onOpenSettings and onOpenTelemetry callbacks on button clicks', () => {
    const handleSettings = vi.fn();
    const handleTelemetry = vi.fn();

    render(
      <Header
        onOpenSettings={handleSettings}
        onOpenTelemetry={handleTelemetry}
        onOpenCommandPalette={vi.fn()}
      />
    );

    const telemetryBtn = screen.getByRole('button', { name: /View system telemetry/i });
    fireEvent.click(telemetryBtn);
    expect(handleTelemetry).toHaveBeenCalledTimes(1);

    const settingsBtn = screen.getByRole('button', { name: /Settings/i });
    fireEvent.click(settingsBtn);
    expect(handleSettings).toHaveBeenCalledTimes(1);
  });
});
