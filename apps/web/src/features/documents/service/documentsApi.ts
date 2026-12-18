// SPDX-License-Identifier: AGPL-3.0-or-later
// Document endpoints of the Zeld API.
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import type { PayoutStatus } from '../../payouts';
import { DocumentsGateway } from '../application/ports';
import {
  CertificateDocument,
  CertificateSummary,
  ChainCheck,
  Payslip,
  PayslipOwner,
} from '../domain/documentTypes';

interface PayslipDto {
  payout_id: string;
  period_start: string;
  period_end: string;
  fiat_amount: string;
  currency: Currency;
  amount_zat: number;
  payout_status: PayoutStatus;
  txid: string | null;
  sha256: string;
}

interface CertificateDto {
  id: string;
  payout_id: string;
  issued_at: string;
  expires_at: string;
}

const MY = '/documents/my';

const PAYSLIPS: Record<PayslipOwner, string> = {
  mine: `${MY}/payslips`,
  company: '/documents/payslips',
};

const toPayslip = (dto: PayslipDto): Payslip => ({
  payoutId: dto.payout_id,
  periodStart: dto.period_start,
  periodEnd: dto.period_end,
  fiatAmount: dto.fiat_amount,
  currency: dto.currency,
  amount: BigInt(dto.amount_zat),
  payoutStatus: dto.payout_status,
  txid: dto.txid,
  sha256: dto.sha256,
});

const toCertificate = (dto: CertificateDto): CertificateSummary => ({
  id: dto.id,
  payoutId: dto.payout_id,
  issuedAt: dto.issued_at,
  expiresAt: dto.expires_at,
});

export const documentsApi = (http: HttpClient): DocumentsGateway => ({
  listPayslips: async () => (await http.get<PayslipDto[]>(PAYSLIPS.mine)).map(toPayslip),

  getPayslip: async (payoutId, owner) => {
    const dto = await http.get<PayslipDto & { memo_consistent: boolean }>(
      `${PAYSLIPS[owner]}/${payoutId}`,
    );
    return { ...toPayslip(dto), memoConsistent: dto.memo_consistent };
  },

  checkChain: (payoutId, owner) =>
    http.get<ChainCheck>(`${PAYSLIPS[owner]}/${payoutId}/chain-check`),

  listCertificates: async () =>
    (await http.get<CertificateDto[]>(`${MY}/certificates`)).map(toCertificate),

  issueCertificate: async (payoutId) =>
    toCertificate(await http.post<CertificateDto>(`${MY}/certificates`, { payout_id: payoutId })),

  getCertificate: async (certificateId) =>
    (await http.get<{ document: CertificateDocument }>(`${MY}/certificates/${certificateId}`))
      .document,

  downloadAuditPackage: (periodId) => http.getBlob(`/documents/periods/${periodId}/audit-package`),
});
