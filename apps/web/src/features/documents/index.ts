// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the documents feature.
export { DocumentsPage } from './ui/pages/DocumentsPage/DocumentsPage';
export { AuditPackageButton } from './ui/components/AuditPackageButton/AuditPackageButton';
export { PayslipButton } from './ui/components/PayslipButton/PayslipButton';
export { ChainCheckResult } from './ui/components/ChainCheckResult/ChainCheckResult';
export type { ChainCheck } from './domain/documentTypes';
export { documentsApi } from './service/documentsApi';
export type { DocumentsGateway } from './application/ports';
