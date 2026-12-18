// SPDX-License-Identifier: AGPL-3.0-or-later
// Payslips of the employee: check one against the Zcash network or get a certificate for a bank.
import React, { useState } from 'react';
import { FileCheck2, ScanSearch } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { PayoutStatusBadge } from '../../../../payouts';
import { canCertify, Payslip } from '../../../domain/documentTypes';
import { useChainCheck, useIssueCertificate } from '../../hooks/useDocuments';
import { ChainCheckResult } from '../ChainCheckResult/ChainCheckResult';
import { PayslipModal } from '../PayslipModal/PayslipModal';
import s from './PayslipsCard.module.css';

const PayslipRow: React.FC<{ payslip: Payslip; onOpen: () => void }> = ({ payslip, onOpen }) => {
  const check = useChainCheck('mine');
  const issue = useIssueCertificate();

  return (
    <tr>
      <td>
        <button type="button" className={s.link} onClick={onOpen}>
          {formatDate(payslip.periodStart)} – {formatDate(payslip.periodEnd)}
        </button>
      </td>
      <td data-mono>{formatFiat(payslip.fiatAmount, payslip.currency)}</td>
      <td data-mono>{formatCoins(payslip.amount, 4)} TAZ</td>
      <td>
        <PayoutStatusBadge status={payslip.payoutStatus} />
        {check.data && (
          <div data-below>
            <ChainCheckResult check={check.data} />
          </div>
        )}
        {(check.error || issue.error) && (
          <div data-below>
            <ErrorNotice error={check.error ?? issue.error} />
          </div>
        )}
      </td>
      <td data-right>
        <div className={s.actions}>
          <Button
            variant="secondary"
            size="sm"
            loading={check.isPending}
            onClick={() => check.mutate(payslip.payoutId)}
          >
            {!check.isPending && <ScanSearch size={14} />} Check
          </Button>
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
      </td>
    </tr>
  );
};

export const PayslipsCard: React.FC<{ payslips: Payslip[] }> = ({ payslips }) => {
  const [openId, setOpenId] = useState<string | null>(null);

  return (
    <>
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
            <PayslipRow
              key={payslip.payoutId}
              payslip={payslip}
              onOpen={() => setOpenId(payslip.payoutId)}
            />
          ))}
        </tbody>
      </TableCard>
      {openId && <PayslipModal payoutId={openId} owner="mine" onClose={() => setOpenId(null)} />}
    </>
  );
};
