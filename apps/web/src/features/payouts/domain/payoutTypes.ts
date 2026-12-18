// SPDX-License-Identifier: AGPL-3.0-or-later
// Payouts sent from the company wallet to employees.
import { Zatoshi } from '../../../shared/domain/money';
import { Currency } from '../../../shared/domain/types';

export type PayoutStatus = 'pending' | 'sending' | 'unknown' | 'sent' | 'confirmed' | 'failed';

export const PAYOUT_STATUSES: PayoutStatus[] = [
  'pending',
  'sending',
  'unknown',
  'sent',
  'confirmed',
  'failed',
];

export interface Payout {
  id: string;
  employeeId: string;
  kind: 'salary' | 'bonus';
  status: PayoutStatus;
  errorCode: string | null;
  amount: Zatoshi;
  fiatAmount: string;
  currency: Currency;
  txid: string | null;
  attempt: number;
  createdAt: string;
}

export interface PayoutFilter {
  status?: PayoutStatus;
  employeeId?: string;
}

// **Important: a payout with an unknown outcome is never sent again until the wallet proves it expired
export const canRetry = (payout: Payout): boolean =>
  payout.status === 'failed' || payout.status === 'pending';
