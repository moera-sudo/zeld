// SPDX-License-Identifier: AGPL-3.0-or-later
// The company wallet: balance, lock state, top-up address and payment requests.
import { z } from 'zod';
import { parseCoins, Zatoshi } from '../../../shared/domain/money';

export interface CompanyAccount {
  spendable: Zatoshi;
  // Waits for confirmations
  pending: Zatoshi;
  // Locked after every restart of the wallet service, payouts stop until it is unlocked
  locked: boolean;
  connected: boolean;
  synced: boolean;
  chainHeight: number;
  scannedHeight: number;
}

export interface TopUpAddress {
  address: string;
  // ZIP-321 link that wallets open
  paymentUri: string;
}

export interface PaymentRequest {
  amount: Zatoshi;
  memo: string;
}

// The same limits as in the API
const MAX_ZATOSHI = 2_100_000_000_000_000n;
const MAX_MEMO_BYTES = 512;

export const paymentRequestSchema = z.object({
  amount: z
    .string()
    .trim()
    .regex(/^\d+([.,]\d{1,8})?$/, 'Enter an amount with at most 8 decimals')
    .refine((value) => parseCoins(value) > 0n, 'The amount must be greater than zero')
    .refine((value) => parseCoins(value) <= MAX_ZATOSHI, 'The amount is too large'),
  memo: z
    .string()
    .refine(
      (value) => new TextEncoder().encode(value).length <= MAX_MEMO_BYTES,
      `At most ${MAX_MEMO_BYTES} bytes`,
    ),
});
