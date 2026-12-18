// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of payslips and certificates, and the downloads of signed files.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { saveBlob, saveJson } from '../../../../shared/lib/download';
import { CertificateSummary } from '../../domain/documentTypes';

export const documentsKeys = {
  payslips: ['documents', 'payslips'] as const,
  payslip: (payoutId: string) => ['documents', 'payslips', payoutId] as const,
  certificates: ['documents', 'certificates'] as const,
};

export const usePayslips = () => {
  const { documentsGateway } = useContainer();
  return useQuery({ queryKey: documentsKeys.payslips, queryFn: documentsGateway.listPayslips });
};

export const usePayslip = (payoutId: string) => {
  const { documentsGateway } = useContainer();
  return useQuery({
    queryKey: documentsKeys.payslip(payoutId),
    queryFn: () => documentsGateway.getPayslip(payoutId),
  });
};

// Asked on demand: the check looks at the Zcash network every time
export const useChainCheck = () => {
  const { documentsGateway } = useContainer();
  return useMutation({ mutationFn: documentsGateway.checkChain });
};

export const useCertificates = () => {
  const { documentsGateway } = useContainer();
  return useQuery({
    queryKey: documentsKeys.certificates,
    queryFn: documentsGateway.listCertificates,
  });
};

export const useIssueCertificate = () => {
  const { documentsGateway } = useContainer();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: documentsGateway.issueCertificate,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: documentsKeys.certificates }),
  });
};

export const useDownloadCertificate = () => {
  const { documentsGateway } = useContainer();
  return useMutation({
    mutationFn: async (certificate: CertificateSummary) =>
      saveJson(
        await documentsGateway.getCertificate(certificate.id),
        `income-certificate-${certificate.issuedAt.slice(0, 10)}.json`,
      ),
  });
};

export const useAuditPackage = () => {
  const { documentsGateway } = useContainer();
  return useMutation({
    mutationFn: async ({ periodId, fileName }: { periodId: string; fileName: string }) =>
      saveBlob(await documentsGateway.downloadAuditPackage(periodId), fileName),
  });
};
