// SPDX-License-Identifier: AGPL-3.0-or-later
// One-off bonuses: a draft that the accountant pays or cancels.
import { z } from 'zod';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';

export type BonusStatus = 'draft' | 'approved' | 'cancelled';

export interface Bonus {
  id: string;
  employeeId: string;
  // Decimal string, e.g. "150.00"
  amount: string;
  currency: Currency;
  reason: string | null;
  status: BonusStatus;
  createdAt: string;
}

export interface NewBonus {
  employeeId: string;
  amount: string;
  currency: Currency;
  reason: string;
}

// Paying creates a payout, it may wait, e.g. until the salaries of a period are paid
export interface PaidBonus {
  bonus: Bonus;
  payoutProblem: Problem | null;
}

// The same limits as in the API
export const newBonusSchema = z.object({
  employeeId: z.string().min(1, 'Choose the employee'),
  amount: z
    .string()
    .trim()
    .regex(/^\d{1,16}(\.\d{1,2})?$/, 'Enter an amount with at most 2 decimals')
    .refine((value) => Number(value) > 0, 'The amount must be greater than zero'),
  currency: z.enum(['USD', 'KZT']),
  reason: z.string().trim().max(200, 'At most 200 characters'),
});
