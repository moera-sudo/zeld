// SPDX-License-Identifier: AGPL-3.0-or-later
// Payslips of the employee: open one to check it against the Zcash network, or get a certificate.
import React from 'react';
import { FileCheck2 } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { PayoutStatusBadge } from '../../../../payouts';
import { canCertify, Payslip } from '../../../domain/documentTypes';
import { useIssueCertificate } from '../../hooks/useDocuments';
import { PayslipButton } from '../PayslipButton/PayslipButton';
import s from './PayslipsCard.module.css';

const PayslipRow: React.FC<{ payslip: Payslip }> = ({ payslip }) => {
  const issue = useIssueCertificate();

  return (
    <tr>
      <td className={s.period}>
        {formatDate(payslip.periodStart)} – {formatDate(payslip.periodEnd)}
      </td>
      <td data-mono>{formatFiat(payslip.fiatAmount, payslip.currency)}</td>
      <td data-mono>{formatCoins(payslip.amount, 4)} TAZ</td>
      <td>
        <PayoutStatusBadge status={payslip.payoutStatus} />
      </td>
      <td data-right>
        <div className={s.actions}>
          <PayslipButton payoutId={payslip.payoutId} owner="mine" />
          {canCertify(payslip) && (
            <Button
              size="sm"
              loading={issue.isPending}
              disabled={issue.isSuccess}
              onClick={() => issue.mutate(payslip.payoutId)}
            >
              {!issue.isPending && <FileCheck2 size={14} />}
              {issue.isSuccess ? 'Certificate ready' : 'Get certificate'}
            </Button>
          )}
        </div>
        {issue.error && (
          <div data-below>
            <ErrorNotice error={issue.error} />
          </div>
        )}
      </td>
    </tr>
  );
};

export const PayslipsCard: React.FC<{ payslips: Payslip[] }> = ({ payslips }) => (
  <TableCard title="Payslips" isEmpty={payslips.length === 0} empty="No payslips yet">
    <thead>
      <tr>
        <th>Period</th>
        <th>Salary</th>
        <th>Paid</th>
        <th>Status</th>
        <th data-right>Actions</th>
      </tr>
    </thead>
    <tbody>
      {payslips.map((payslip) => (
        <PayslipRow key={payslip.payoutId} payslip={payslip} />
      ))}
    </tbody>
  </TableCard>
);
