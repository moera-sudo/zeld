// SPDX-License-Identifier: AGPL-3.0-or-later
// Payouts sent from the company wallet to employees.
import { Zatoshi } from '../../../shared/domain/money';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';

export type PayoutStatus =
  'pending' | 'sending' | 'unknown' | 'sent' | 'confirmed' | 'failed' | 'cancelled';

export const PAYOUT_STATUSES: PayoutStatus[] = [
  'pending',
  'sending',
  'unknown',
  'sent',
  'confirmed',
  'failed',
  'cancelled',
];

export type PayoutKind = 'salary' | 'bonus';

export const PAYOUT_KIND: Record<PayoutKind, string> = { salary: 'Salary', bonus: 'Bonus' };

export interface Payout {
  id: string;
  employeeId: string;
  kind: PayoutKind;
  status: PayoutStatus;
  // Why the payout waits or failed, null once it is sent
  problem: Problem | null;
  amount: Zatoshi;
  networkFee: Zatoshi | null;
  fiatAmount: string;
  currency: Currency;
  // ZEC price in the salary currency at the moment of the payout
  rate: string;
  txid: string | null;
  attempt: number;
  createdAt: string;
  sentAt: string | null;
  confirmedAt: string | null;
}

export interface PayoutFilter {
  status?: PayoutStatus;
  employeeId?: string;
}

// **Important: a payout with an unknown outcome is never sent again until the wallet proves it expired
export const canRetry = (payout: Payout): boolean =>
  payout.status === 'failed' || payout.status === 'pending';

// The same payouts: no money has left. The API still asks the wallet about a frozen one
export const canCancel = canRetry;
