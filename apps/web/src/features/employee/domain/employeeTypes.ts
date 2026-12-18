// SPDX-License-Identifier: AGPL-3.0-or-later
// Own profile of an employee and the shielded address that receives the salary.
import { z } from 'zod';
import { Zatoshi } from '../../../shared/domain/money';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';
import type { PayoutStatus } from '../../payouts';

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
  code: z
    .string()
    .trim()
    .regex(/^\d{6}$/, 'The code has 6 digits'),
});

// A payout of this employee. What happens with the company money is not shown here
export interface MyPayout {
  id: string;
  kind: 'salary' | 'bonus';
  status: PayoutStatus;
  amount: Zatoshi;
  fiatAmount: string;
  currency: Currency;
  rate: string;
  txid: string | null;
  createdAt: string;
  confirmedAt: string | null;
  problem: Problem | null;
}

// A Zcash name (ZNS) that points to the payout address, so the employee can change it in one place
export type ZnsStatus = 'pending' | 'active' | 'changed';

export interface ZnsBinding {
  name: string;
  address: string | null;
  status: ZnsStatus;
  checkedAt: string;
  problem: Problem | null;
}

export const znsNameSchema = z.object({
  name: z.string().trim().min(1, 'Enter the name').max(64, 'At most 64 characters'),
});
