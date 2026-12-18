// SPDX-License-Identifier: AGPL-3.0-or-later
// Payslips and income certificates of the employee.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { CertificatesCard } from '../../components/CertificatesCard/CertificatesCard';
import { PayslipsCard } from '../../components/PayslipsCard/PayslipsCard';
import { useCertificates, usePayslips } from '../../hooks/useDocuments';

export const DocumentsPage: React.FC = () => {
  const payslips = usePayslips();
  const certificates = useCertificates();

  return (
    <>
      <PageHeader title="Documents" />
      <QueryState query={payslips} errorTitle="Payslips are not loaded">
        {(list) => <PayslipsCard payslips={list} />}
      </QueryState>
      <QueryState query={certificates} errorTitle="Certificates are not loaded">
        {(list) => <CertificatesCard certificates={list} />}
      </QueryState>
    </>
  );
};
