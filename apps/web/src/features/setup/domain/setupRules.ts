// SPDX-License-Identifier: AGPL-3.0-or-later
// Form rules of the wizard, the same as in the API.
import { z } from 'zod';
import { newLoginSchema, newPasswordSchema } from '../../auth';
import { companyNameSchema } from '../../settings';

// The API needs at least three words
export const SEED_CHECK_POSITIONS = [3, 11, 19] as const;

const passwordsMatch = (form: { password: string; confirmPassword: string }) =>
  form.password === form.confirmPassword;
const mismatch = { path: ['confirmPassword'], message: 'Passwords do not match' };

export const companySchema = z
  .object({
    setupCode: z.string().trim().min(1, 'Enter the setup code').max(64, 'The code is too long'),
    companyName: companyNameSchema,
    currency: z.enum(['USD', 'KZT']),
    timezone: z.string(),
    login: newLoginSchema,
    password: newPasswordSchema,
    confirmPassword: z.string(),
  })
  .refine(passwordsMatch, mismatch);

const walletPasswordFields = {
  password: z.string().min(12, 'At least 12 characters').max(128, 'At most 128 characters'),
  confirmPassword: z.string(),
};

export const createWalletSchema = z.object(walletPasswordFields).refine(passwordsMatch, mismatch);

export const importWalletSchema = z
  .object({
    ...walletPasswordFields,
    seedPhrase: z
      .string()
      .trim()
      .min(1, 'Enter the seed phrase')
      .max(400, 'The seed phrase is too long'),
    birthdayHeight: z
      .string()
      .trim()
      .regex(/^\d{0,9}$/, 'Enter a block number or leave the field empty'),
  })
  .refine(passwordsMatch, mismatch);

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
