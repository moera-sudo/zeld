// SPDX-License-Identifier: AGPL-3.0-or-later
// Public certificate verification endpoint of the Zeld API.
import { HttpClient } from '../../../shared/http/httpClient';
import type { ChainCheck } from '../../documents';
import { VerifyGateway } from '../application/ports';
import { CertifiedIncome, VerificationStatus } from '../domain/verifyTypes';

interface PayloadDto {
  employee?: { full_name?: string };
  period?: { start?: string; end?: string };
  amount?: { fiat?: string; currency?: string; zec_zatoshi?: number };
  payment?: { txid?: string | null };
  issued_at?: string;
}

interface PublicKeyDto {
  company_name: string;
  active: boolean;
}

interface VerificationDto {
  status: VerificationStatus;
  checks: {
    format: boolean;
    hash: boolean;
    signature: boolean;
    known_key: boolean;
    not_expired: boolean;
  };
  issuer: string | null;
  payload: PayloadDto | null;
  chain: ChainCheck | null;
}

const toIncome = (payload: PayloadDto | null): CertifiedIncome | null =>
  payload && {
    employeeName: payload.employee?.full_name ?? '—',
    periodStart: payload.period?.start ?? '',
    periodEnd: payload.period?.end ?? '',
    fiatAmount: payload.amount?.fiat ?? '0',
    currency: payload.amount?.currency ?? '',
    amountZatoshi: BigInt(payload.amount?.zec_zatoshi ?? 0),
    txid: payload.payment?.txid ?? null,
    issuedAt: payload.issued_at ?? '',
  };

export const verifyApi = (http: HttpClient): VerifyGateway => ({
  verifyCertificate: async (document) => {
    const dto = await http.post<VerificationDto>('/verify/certificate', document, { token: null });
    return {
      status: dto.status,
      checks: {
        format: dto.checks.format,
        hash: dto.checks.hash,
        signature: dto.checks.signature,
        knownKey: dto.checks.known_key,
        notExpired: dto.checks.not_expired,
      },
      issuer: dto.issuer,
      income: toIncome(dto.payload),
      chain: dto.chain,
    };
  },

  getIssuer: async () => {
    const keys = await http.get<PublicKeyDto[]>('/verify/keys', { token: null });
    return (keys.find((key) => key.active) ?? keys[0])?.company_name ?? null;
  },
});
