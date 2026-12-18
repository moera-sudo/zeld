// SPDX-License-Identifier: AGPL-3.0-or-later
// What a bank learns when it checks an income certificate.
import type { ChainCheck } from '../../documents';

export type VerificationStatus = 'valid' | 'expired' | 'unknown_key' | 'invalid';

export interface VerificationChecks {
  format: boolean;
  hash: boolean;
  signature: boolean;
  knownKey: boolean;
  notExpired: boolean;
}

// The facts of a valid certificate that a person reads
export interface CertifiedIncome {
  employeeName: string;
  periodStart: string;
  periodEnd: string;
  fiatAmount: string;
  currency: string;
  amountZatoshi: bigint;
  txid: string | null;
  issuedAt: string;
}

export interface Verification {
  status: VerificationStatus;
  checks: VerificationChecks;
  issuer: string | null;
  income: CertifiedIncome | null;
  chain: ChainCheck | null;
}

// The file must be JSON, the rest is checked by the server
export function parseCertificateFile(text: string): Record<string, unknown> | null {
  try {
    const data: unknown = JSON.parse(text);
    return typeof data === 'object' && data !== null && !Array.isArray(data)
      ? (data as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}
