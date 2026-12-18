// SPDX-License-Identifier: AGPL-3.0-or-later
// Payslips of payouts, their check against the Zcash network and signed income certificates.
import { Zatoshi } from '../../../shared/domain/money';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';
import type { PayoutStatus } from '../../payouts';

// Whose payslips: the employee's own, or any payslip of the company for the accountant
export type PayslipOwner = 'mine' | 'company';

export interface Payslip {
  payoutId: string;
  periodStart: string;
  periodEnd: string;
  fiatAmount: string;
  currency: Currency;
  amount: Zatoshi;
  payoutStatus: PayoutStatus;
  txid: string | null;
  // Fingerprint of the payslip, the payout carries it in the note of the transfer
  sha256: string;
}

export interface PayslipDetails extends Payslip {
  // Whether the note of the transfer holds this fingerprint
  memoConsistent: boolean;
}

export type ChainCheckStatus =
  | 'match'
  | 'mismatch'
  | 'not_a_payslip'
  | 'transaction_unknown'
  | 'not_sent'
  | 'wallet_unavailable';

export interface ChainCheck {
  status: ChainCheckStatus;
  // Null for a match
  problem: Problem | null;
}

export interface CertificateSummary {
  id: string;
  payoutId: string;
  issuedAt: string;
  expiresAt: string;
}

// The signed file for a bank, kept exactly as the server made it, or the signature breaks
export type CertificateDocument = Record<string, unknown>;

// Only a confirmed payout gets a certificate
export const canCertify = (payslip: Payslip): boolean => payslip.payoutStatus === 'confirmed';
