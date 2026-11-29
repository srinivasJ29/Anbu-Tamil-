/**
 * Mozhi AI - Typed Client Error Hierarchy
 * Strongly-typed error classes covering Network, Timeout, Server, Empty, and RateLimited failures.
 */

export type ErrorKind = 'Network' | 'Timeout' | 'Server' | 'Empty' | 'RateLimited';

export class AppError extends Error {
  public readonly kind: ErrorKind;
  public readonly userMessageEn: string;
  public readonly userMessageTa: string;
  public readonly retryable: boolean;

  constructor(
    kind: ErrorKind,
    userMessageEn: string,
    userMessageTa: string,
    retryable = false,
    originalError?: unknown
  ) {
    super(userMessageEn);
    this.name = `${kind}Error`;
    this.kind = kind;
    this.userMessageEn = userMessageEn;
    this.userMessageTa = userMessageTa;
    this.retryable = retryable;
    if (originalError && typeof originalError === 'object') {
      (this as any).cause = originalError;
    }
  }
}

export class NetworkError extends AppError {
  constructor(detail?: string, cause?: unknown) {
    super(
      'Network',
      detail || 'Unable to connect to translation server. Please check your network connection.',
      'மொழிபெயர்ப்பு சேவையகத்துடன் இணைக்க முடியவில்லை. பிணைய இணைப்பைச் சரிபார்க்கவும்.',
      true,
      cause
    );
  }
}

export class TimeoutError extends AppError {
  constructor(timeoutMs: number) {
    super(
      'Timeout',
      `Request timed out after ${Math.round(timeoutMs / 1000)}s. Please try again.`,
      `கோரிக்கை காலாவதியானது (${Math.round(timeoutMs / 1000)} வினாடிகள்). மீண்டும் முயற்சிக்கவும்.`,
      true
    );
  }
}

export class ServerError extends AppError {
  public readonly statusCode: number;

  constructor(statusCode: number, detail?: string) {
    super(
      'Server',
      detail || `Server returned error status (${statusCode}).`,
      `சேவையகப் பிழை ஏற்பட்டது (${statusCode}).`,
      statusCode >= 500
    );
    this.statusCode = statusCode;
  }
}

export class EmptyContentError extends AppError {
  constructor(messageEn?: string, messageTa?: string) {
    super(
      'Empty',
      messageEn || 'No content provided or no readable text was detected.',
      messageTa || 'உள்ளடக்கம் வழங்கப்படவில்லை அல்லது படிக்கக்கூடிய உரை கண்டறியப்படவில்லை.',
      false
    );
  }
}

export class RateLimitedError extends AppError {
  constructor(detail?: string) {
    super(
      'RateLimited',
      detail || 'Too many requests. Please wait a moment before trying again.',
      'அதிகப்படியான கோரிக்கைகள். சிறிது நேரம் கழித்து மீண்டும் முயற்சிக்கவும்.',
      true
    );
  }
}

export function toAppError(err: unknown): AppError {
  if (err instanceof AppError) return err;
  if (err instanceof DOMException && err.name === 'AbortError') {
    return new TimeoutError(15000);
  }
  if (err instanceof TypeError && err.message.toLowerCase().includes('fetch')) {
    return new NetworkError('Failed to fetch from server', err);
  }
  if (err instanceof Error) {
    return new AppError('Server', err.message, 'பிழை ஏற்பட்டது.', false, err);
  }
  return new AppError('Server', 'An unknown error occurred.', 'தெரியாத பிழை ஏற்பட்டது.', false);
}
