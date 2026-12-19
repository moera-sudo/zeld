// SPDX-License-Identifier: AGPL-3.0-or-later
// People who are paid by the company. The accountant is created by the setup wizard.
import { z } from 'zod';

export type UserStatus = 'invited' | 'pending_verification' | 'active' | 'paused' | 'dismissed';

export const USER_STATUSES: UserStatus[] = [
  'invited',
  'pending_verification',
  'active',
  'paused',
  'dismissed',
];

// In the archive: cannot sign in and is not paid, the history stays
export const isDismissed = (user: CompanyUser): boolean => user.status === 'dismissed';

export interface CompanyUser {
  id: string;
  name: string;
  nickname: string | null;
  jobTitle: string | null;
  status: UserStatus;
  createdAt: string;
}

export interface UserProfile {
  name: string;
  // Null clears the field
  nickname: string | null;
  jobTitle: string | null;
}

export interface Dismissal {
  cancelledPayouts: number;
  // Payouts that may have left already: they arrive as usual
  payoutsInFlight: number;
}

export interface InviteLink {
  url: string;
  purpose: 'registration' | 'password_reset';
  expiresAt: string;
}

// Empty text means "no value", the API keeps null for it
const optionalText = (max: number) =>
  z
    .string()
    .trim()
    .max(max, `At most ${max} characters`)
    .transform((value) => value || null);

// The same limits as in the API
export const userProfileSchema = z.object({
  name: z.string().trim().min(1, 'Enter the full name').max(200, 'At most 200 characters'),
  nickname: optionalText(64),
  jobTitle: optionalText(120),
});
