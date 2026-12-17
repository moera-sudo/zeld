// SPDX-License-Identifier: AGPL-3.0-or-later
// One-time invitation of an employee: registration or a new password.
import { z } from 'zod';
import { newLoginSchema, newPasswordSchema } from '../../auth';

export type InvitePurpose = 'registration' | 'password_reset';

export interface StartedInvite {
  // **Important: valid for 30 minutes and only for this form, never stored
  registrationToken: string;
  purpose: InvitePurpose;
  companyName: string;
  // Known only for a password reset
  login: string | null;
}

export interface Registration {
  registrationToken: string;
  login: string;
  password: string;
}

const passwordsMatch = (form: { password: string; confirmPassword: string }) =>
  form.password === form.confirmPassword;
const mismatch = { path: ['confirmPassword'], message: 'Passwords do not match' };

export const registrationSchema = z
  .object({ login: newLoginSchema, password: newPasswordSchema, confirmPassword: z.string() })
  .refine(passwordsMatch, mismatch);

export const passwordResetSchema = z
  .object({ password: newPasswordSchema, confirmPassword: z.string() })
  .refine(passwordsMatch, mismatch);

// The token is in the fragment, so it never reaches server logs
export const readInviteToken = (hash: string): string | null => {
  const token = hash.replace(/^#/, '').trim();
  return token.length > 0 && token.length <= 100 ? token : null;
};
