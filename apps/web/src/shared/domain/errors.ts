// SPDX-License-Identifier: AGPL-3.0-or-later
// Turns any error into a plain text for the user. The API text is never shown as is.
import { ERROR_TEXTS, getStatusText, RESOLUTION_TEXTS } from './errorTexts';
import { Problem } from './problem';
import { DomainError } from './types';

const UNEXPECTED = 'Something went wrong. Reload the page and try again.';
// Server messages of single fields are technical, the form explains the field itself
const FIELD_HINT = 'Check this field.';

function formatWait(seconds: number): string {
  if (seconds < 60) return `${seconds} s`;
  return `${Math.ceil(seconds / 60)} min`;
}

export function hasCode(error: unknown, ...codes: string[]): error is DomainError {
  return error instanceof DomainError && codes.includes(error.code);
}

export function getErrorMessage(error: unknown): string {
  if (!(error instanceof DomainError)) return UNEXPECTED;
  const message =
    ERROR_TEXTS[error.code] ??
    (error.resolution ? RESOLUTION_TEXTS[error.resolution] : getStatusText(error.status));
  return error.retryAfterSeconds
    ? `${message} You can try again in ${formatWait(error.retryAfterSeconds)}.`
    : message;
}

// An error that tells who has to act is shown like a problem, with the same button or hint
export function toProblem(error: unknown): Problem | null {
  if (!(error instanceof DomainError) || !error.resolution) return null;
  return { code: error.code, message: getErrorMessage(error), resolution: error.resolution };
}

export function getFieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof DomainError)) return {};
  return Object.fromEntries(Object.keys(error.fields).map((field) => [field, FIELD_HINT]));
}

// Error of one form field: a listed API code belongs to the field, as does a validation error
export function getFieldError(
  error: unknown,
  field: string,
  ...codes: string[]
): string | undefined {
  if (codes.length > 0 && hasCode(error, ...codes)) return getErrorMessage(error);
  return getFieldErrors(error)[field];
}

// Whether the error belongs next to a form field, otherwise the page shows it
export function isFieldError(error: unknown, codes: readonly string[]): boolean {
  return hasCode(error, ...codes) || Object.keys(getFieldErrors(error)).length > 0;
}
