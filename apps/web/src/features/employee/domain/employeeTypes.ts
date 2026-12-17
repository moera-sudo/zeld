// SPDX-License-Identifier: AGPL-3.0-or-later
// Own profile of an employee and the shielded address that receives the salary.
import { z } from 'zod';

export type EmployeeStatus = 'invited' | 'pending_verification' | 'active' | 'paused';

export interface EmployeeProfile {
  fullName: string;
  jobTitle: string | null;
  status: EmployeeStatus;
}

export type AddressStatus = 'pending' | 'verified' | 'failed' | 'replaced';

export interface PayoutAddress {
  address: string;
  status: AddressStatus;
  // The code from the test transfer works until then
  codeExpiresAt: string;
  attemptsLeft: number;
  verifiedAt: string | null;
}

export const addressSchema = z.object({
  address: z.string().trim().min(1, 'Enter the address').max(1000, 'The address is too long'),
});

export const codeSchema = z.object({
  code: z.string().trim().regex(/^\d{6}$/, 'The code has 6 digits'),
});
