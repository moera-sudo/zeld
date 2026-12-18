// SPDX-License-Identifier: AGPL-3.0-or-later
// Every payout of the company with its state, and a retry for the failed ones.
import React, { useState } from 'react';
import { RotateCcw } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDateTime, formatFiat } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { Table } from '../../../../../shared/ui/Table/Table';
import { EmployeeSelect, useEmployeeNames } from '../../../../users';
import { canRetry, Payout, PAYOUT_STATUSES, PayoutStatus } from '../../../domain/payoutTypes';
import { PayoutStatusBadge } from '../../components/PayoutStatusBadge/PayoutStatusBadge';
import { PAYOUT_STATUS } from '../../components/PayoutStatusBadge/payoutStatusLook';
import { TransferId } from '../../components/TransferId/TransferId';
import { usePayouts, useRetryPayout } from '../../hooks/usePayouts';
import s from './PayoutsPage.module.css';

const PayoutRow: React.FC<{ payout: Payout; employeeName: string }> = ({
  payout,
  employeeName,
}) => {
  const retry = useRetryPayout();

  return (
    <tr>
      <td className={s.muted}>{formatDateTime(payout.createdAt)}</td>
      <td>
        {employeeName}
        <span className={s.muted}> • {payout.kind}</span>
      </td>
      <td className={s.mono}>{formatCoins(payout.amount, 4)} TAZ</td>
      <td className={s.mono}>{formatFiat(payout.fiatAmount, payout.currency)}</td>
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
      <td className={s.right}>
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
        {retry.error && <span className={s.error}>{getErrorMessage(retry.error)}</span>}
      </td>
    </tr>
  );
};

export const PayoutsPage: React.FC = () => {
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
        <Notice tone="warning">
          Some payouts are being checked: Zeld makes sure the money has not left before it sends
          anything again.
        </Notice>
      )}
      <QueryState query={payouts} errorTitle="Payouts are not loaded">
        {(list) => (
          <Card flush>
            {list.length === 0 ? (
              <p className={s.empty}>No payouts yet</p>
            ) : (
              <Table>
                <thead>
                  <tr>
                    <th>Created</th>
                    <th>Employee</th>
                    <th>Amount</th>
                    <th>Salary</th>
                    <th>Status</th>
                    <th>Transfer</th>
                    <th className={s.right}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {list.map((payout) => (
                    <PayoutRow
                      key={payout.id}
                      payout={payout}
                      employeeName={names.get(payout.employeeId) ?? '—'}
                    />
                  ))}
                </tbody>
              </Table>
            )}
          </Card>
        )}
      </QueryState>
    </>
  );
};
