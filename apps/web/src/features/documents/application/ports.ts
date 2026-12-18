// SPDX-License-Identifier: AGPL-3.0-or-later
// What the documents feature needs from the API.
import {
  CertificateDocument,
  CertificateSummary,
  ChainCheck,
  Payslip,
  PayslipDetails,
} from '../domain/documentTypes';

export interface DocumentsGateway {
  listPayslips(): Promise<Payslip[]>;
  getPayslip(payoutId: string): Promise<PayslipDetails>;
  checkChain(payoutId: string): Promise<ChainCheck>;
  listCertificates(): Promise<CertificateSummary[]>;
  issueCertificate(payoutId: string): Promise<CertificateSummary>;
  getCertificate(certificateId: string): Promise<CertificateDocument>;
  // A ZIP for an auditor, needs a recent password confirmation
  downloadAuditPackage(periodId: string): Promise<Blob>;
}
