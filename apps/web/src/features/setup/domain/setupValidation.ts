// SPDX-License-Identifier: AGPL-3.0-or-later
import { z } from 'zod';

export const companyAccountSchema = z
  .object({
    companyName: z.string().trim().min(2, 'At least 2 characters'),
    adminName: z.string().trim().min(2, 'Enter the administrator name'),
    adminLogin: z
      .string()
      .trim()
      .min(3, 'At least 3 characters')
      .regex(/^[a-zA-Z0-9._-]+$/, 'Only Latin letters, digits and . _ -'),
    password: z.string().min(10, 'At least 10 characters — this password encrypts the spending key'),
    confirmPassword: z.string(),
  })
  .refine((v) => v.password === v.confirmPassword, {
    path: ['confirmPassword'],
    message: 'Passwords do not match',
  });

export function getPasswordStrength(password: string): {
  score: 0 | 1 | 2 | 3 | 4;
  label: string;
} {
  let score = 0;
  if (password.length >= 10) score += 1;
  if (/\p{Lu}/u.test(password) && /\p{Ll}/u.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^\p{L}\d]/u.test(password)) score += 1;

  const labels = ['Very weak', 'Weak', 'Fair', 'Strong', 'Excellent'];
  return { score: score as 0 | 1 | 2 | 3 | 4, label: labels[score] };
}

// Check words #3, #11, #19 (indices 2, 10, 18)
export const SEED_CHECK_INDICES = [3, 11, 19] as const;

export function verifySeedCheckWords(
  words: string[],
  answers: { w3: string; w11: string; w19: string },
): boolean {
  if (words.length !== 24) return false;
  return (
    words[2].toLowerCase() === answers.w3.trim().toLowerCase() &&
    words[10].toLowerCase() === answers.w11.trim().toLowerCase() &&
    words[18].toLowerCase() === answers.w19.trim().toLowerCase()
  );
}

export function validateImportSecret(secret: string): { valid: boolean; reason?: string } {
  const clean = secret.trim();
  if (!clean) return { valid: false, reason: 'Paste 24 words or a spending key' };
  const words = clean.split(/\s+/);
  if (words.length === 24) return { valid: true };
  if (clean.startsWith('secret-extended-key-') || clean.startsWith('zxviews') === false && clean.length > 40 && words.length === 1) {
    return { valid: true };
  }
  return {
    valid: false,
    reason: 'Expected a 24-word seed phrase or a valid spending key',
  };
}