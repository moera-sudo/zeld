// SPDX-License-Identifier: AGPL-3.0-or-later
// Signed income certificates: the employee downloads the file and gives it to a bank.
import React, { useState } from 'react';
import { Download } from 'lucide-react';
import { formatDate } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { CertificateSummary } from '../../../domain/documentTypes';
import { useDownloadCertificate } from '../../hooks/useDocuments';
import s from './CertificatesCard.module.css';

// The bank checks the file on the public page of this Zeld
const VERIFY_URL = `${window.location.origin}/verify`;

const CertificateRow: React.FC<{ certificate: CertificateSummary }> = ({ certificate }) => {
  const download = useDownloadCertificate();
  // The moment of the first render is enough, the list is short-lived
  const [now] = useState(Date.now);
  const isExpired = new Date(certificate.expiresAt).getTime() <= now;

  return (
    <tr>
      <td>{formatDate(certificate.issuedAt)}</td>
      <td data-muted>
        {isExpired ? 'Expired' : 'Valid until'} {formatDate(certificate.expiresAt)}
      </td>
      <td data-right>
        <Button
          variant="secondary"
          size="sm"
          loading={download.isPending}
          onClick={() => download.mutate(certificate)}
        >
          {!download.isPending && <Download size={14} />} Download
        </Button>
        {download.error && (
          <div data-below>
            <ErrorNotice error={download.error} />
          </div>
        )}
      </td>
    </tr>
  );
};

export const CertificatesCard: React.FC<{ certificates: CertificateSummary[] }> = ({
  certificates,
}) => (
  <div className={s.wrap}>
    <TableCard
      title="Income certificates"
      isEmpty={certificates.length === 0}
      empty="No certificates yet"
    >
      <thead>
        <tr>
          <th>Issued</th>
          <th>Validity</th>
          <th data-right>File</th>
        </tr>
      </thead>
      <tbody>
        {certificates.map((certificate) => (
          <CertificateRow key={certificate.id} certificate={certificate} />
        ))}
      </tbody>
    </TableCard>
    {certificates.length > 0 && (
      <p className={s.hint}>
        Give the file to your bank:{' '}
        <a className={s.link} href={VERIFY_URL} target="_blank" rel="noopener noreferrer">
          {VERIFY_URL}
        </a>
      </p>
    )}
  </div>
);
