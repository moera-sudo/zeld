// SPDX-License-Identifier: AGPL-3.0-or-later
// Turns any error into a text for the user.
import { DomainError } from './types';

// The API text is used for every code that is not listed here
const MESSAGES: Record<string, string> = {
  validation_error: 'Some fields are filled in incorrectly',
  internal_error: 'Something went wrong on the server. Try again or check the server log.',
  wallet_unavailable: 'The wallet service or the Zcash network is unavailable. Try again in a moment.',
  wallet_timeout: 'The wallet did not answer in time. Try again in a moment.',
};

function formatWait(seconds: number): string {
  if (seconds < 60) return `${seconds} s`;
  return `${Math.ceil(seconds / 60)} min`;
}

export function hasCode(error: unknown, ...codes: string[]): error is DomainError {
  return error instanceof DomainError && codes.includes(error.code);
}

export function getErrorMessage(error: unknown): string {
  if (!(error instanceof DomainError)) return 'Unexpected error. Reload the page and try again.';
  if (error.code === 'too_many_attempts' && error.retryAfterSeconds) {
    return `Too many failed attempts. Try again in ${formatWait(error.retryAfterSeconds)}.`;
  }
  const message = MESSAGES[error.code] ?? error.message;
  return error.retryAfterSeconds
    ? `${message} Try again in ${formatWait(error.retryAfterSeconds)}.`
    : message;
}

export function getFieldErrors(error: unknown): Record<string, string> {
  return error instanceof DomainError ? error.fields : {};
}

// Error of one form field: a listed API code is shown next to the field, as is a validation message
export function getFieldError(error: unknown, field: string, ...codes: string[]): string | undefined {
  if (codes.length > 0 && hasCode(error, ...codes)) return error.message;
  return getFieldErrors(error)[field];
}

// Whether the error belongs next to a form field, otherwise the page shows it
export function isFieldError(error: unknown, codes: readonly string[]): boolean {
  return hasCode(error, ...codes) || Object.keys(getFieldErrors(error)).length > 0;
}
