// SPDX-License-Identifier: AGPL-3.0-or-later
// Every payout of the company with its state, and a retry for the failed ones.
import React, { useState } from 'react';
import { Ban, RotateCcw } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDateTime, formatFiat } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { EmployeeSelect, useEmployeeNames } from '../../../../users';
import {
  canCancel,
  canRetry,
  Payout,
  PAYOUT_KIND,
  PAYOUT_STATUSES,
  PayoutStatus,
} from '../../../domain/payoutTypes';
import { CancelPayoutModal } from '../../components/CancelPayoutModal/CancelPayoutModal';
import { PayoutStatusBadge } from '../../components/PayoutStatusBadge/PayoutStatusBadge';
import { PAYOUT_STATUS } from '../../components/PayoutStatusBadge/payoutStatusLook';
import { TransferId } from '../../components/TransferId/TransferId';
import { usePayouts, useRetryPayout } from '../../hooks/usePayouts';
import s from './PayoutsPage.module.css';

// The router puts the payslip button of the documents feature here, for salary payouts
export type PayslipSlot = (payoutId: string) => React.ReactNode;

const PayoutRow: React.FC<{ payout: Payout; employeeName: string; payslip?: PayslipSlot }> = ({
  payout,
  employeeName,
  payslip,
}) => {
  const retry = useRetryPayout();
  const [isCancelling, setIsCancelling] = useState(false);

  return (
    <tr>
      <td data-muted>{formatDateTime(payout.createdAt)}</td>
      <td>{employeeName}</td>
      <td>{PAYOUT_KIND[payout.kind]}</td>
      <td data-mono>{formatCoins(payout.amount, 4)} TAZ</td>
      <td data-mono>{formatFiat(payout.fiatAmount, payout.currency)}</td>
      <td>
        <PayoutStatusBadge status={payout.status} />
        {payout.problem && (
          <div data-below>
            <ProblemNote problem={payout.problem} />
          </div>
        )}
      </td>
      <td>
        <TransferId txid={payout.txid} />
      </td>
      <td data-right>
        <div className={s.actions}>
          {payout.kind === 'salary' && payslip?.(payout.id)}
          {canRetry(payout) && (
            <Button
              variant="secondary"
              size="sm"
              loading={retry.isPending}
              onClick={() => retry.mutate(payout.id)}
            >
              {!retry.isPending && <RotateCcw size={14} />}
              Retry
            </Button>
          )}
          {canCancel(payout) && (
            <Button variant="ghost" size="sm" onClick={() => setIsCancelling(true)}>
              <Ban size={14} />
              Cancel
            </Button>
          )}
        </div>
        {retry.error && <span className={s.error}>{getErrorMessage(retry.error)}</span>}
        {isCancelling && (
          <CancelPayoutModal
            payout={payout}
            employeeName={employeeName}
            onClose={() => setIsCancelling(false)}
          />
        )}
      </td>
    </tr>
  );
};

export const PayoutsPage: React.FC<{ payslip?: PayslipSlot }> = ({ payslip }) => {
  const [status, setStatus] = useState<PayoutStatus | ''>('');
  const [employeeId, setEmployeeId] = useState('');
  const payouts = usePayouts({ status: status || undefined, employeeId: employeeId || undefined });
  const names = useEmployeeNames();

  return (
    <>
      <PageHeader title="Payouts" />
      <div className={s.filters}>
        <SelectField
          label="Status"
          value={status}
          onChange={(e) => setStatus(e.target.value as PayoutStatus | '')}
        >
          <option value="">All statuses</option>
          {PAYOUT_STATUSES.map((value) => (
            <option key={value} value={value}>
              {PAYOUT_STATUS[value].label}
            </option>
          ))}
        </SelectField>
        <EmployeeSelect value={employeeId} onChange={setEmployeeId} />
      </div>
      {payouts.data?.some((payout) => payout.status === 'unknown') && (
        <Notice tone="warning">Some payouts are being checked.</Notice>
      )}
      <QueryState query={payouts} errorTitle="Payouts are not loaded">
        {(list) => (
          <TableCard isEmpty={list.length === 0} empty="No payouts yet">
            <thead>
              <tr>
                <th>Created</th>
                <th>Employee</th>
                <th>Type</th>
                <th>Amount</th>
                <th>Salary</th>
                <th>Status</th>
                <th>Transfer</th>
                <th data-right>Actions</th>
              </tr>
            </thead>
            <tbody>
              {list.map((payout) => (
                <PayoutRow
                  key={payout.id}
                  payout={payout}
                  employeeName={names.get(payout.employeeId) ?? '—'}
                  payslip={payslip}
                />
              ))}
            </tbody>
          </TableCard>
        )}
      </QueryState>
    </>
  );
};
