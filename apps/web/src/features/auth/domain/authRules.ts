// SPDX-License-Identifier: AGPL-3.0-or-later
// Rules of the login and the password.
import { z } from 'zod';
import { Role } from '../../../shared/domain/types';

export interface LoginCredentials {
  login: string;
  password: string;
}

export function getHomePathByRole(role: Role): string {
  return role === 'accountant' ? '/app' : '/me';
}

// The same rules as in the API
export const newLoginSchema = z
  .string()
  .trim()
  .min(3, 'At least 3 characters')
  .max(254, 'At most 254 characters')
  .regex(/^[A-Za-z0-9._@+-]+$/, 'Only Latin letters, digits and . _ @ + -');

export const newPasswordSchema = z
  .string()
  .min(10, 'At least 10 characters')
  .max(128, 'At most 128 characters')
  .refine((value) => value.trim().length > 0, 'The password must not consist of spaces');
