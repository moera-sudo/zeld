// SPDX-License-Identifier: AGPL-3.0-or-later
// Own payouts of the employee and why a payout waits, when it does.
import React from 'react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { PayoutStatusBadge, TransferId } from '../../../../payouts';
import { useMyPayouts } from '../../hooks/useEmployee';

const KIND = { salary: 'Salary', bonus: 'Bonus' } as const;

export const MyPayoutsPage: React.FC = () => {
  const payouts = useMyPayouts();

  return (
    <>
      <PageHeader title="Payouts" />
      <QueryState query={payouts} errorTitle="Payouts are not loaded">
        {(list) => (
          <TableCard isEmpty={list.length === 0} empty="No payouts yet">
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Amount</th>
                <th>Salary</th>
                <th>ZEC price</th>
                <th>Status</th>
                <th>Transfer</th>
              </tr>
            </thead>
            <tbody>
              {list.map((payout) => (
                <tr key={payout.id}>
                  <td data-muted>{formatDate(payout.createdAt)}</td>
                  <td>{KIND[payout.kind]}</td>
                  <td data-mono>{formatCoins(payout.amount, 4)} TAZ</td>
                  <td data-mono>{formatFiat(payout.fiatAmount, payout.currency)}</td>
                  <td data-mono>{formatFiat(payout.rate, payout.currency)}</td>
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
                </tr>
              ))}
            </tbody>
          </TableCard>
        )}
      </QueryState>
    </>
  );
};
