// SPDX-License-Identifier: AGPL-3.0-or-later
// One-off bonuses of the team: create a draft, then pay or cancel it.
import React, { useState } from 'react';
import { Plus, Send, X } from 'lucide-react';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { useEmployeeNames } from '../../../../users';
import { Bonus, BonusStatus } from '../../../domain/bonusTypes';
import { NewBonusModal } from '../../components/NewBonusModal/NewBonusModal';
import { useBonusActions, useBonuses } from '../../hooks/useBonuses';
import s from './BonusesPage.module.css';

const STATUS: Record<BonusStatus, { label: string; tone: BadgeTone }> = {
  draft: { label: 'Not paid yet', tone: 'neutral' },
  approved: { label: 'Sent to payouts', tone: 'success' },
  cancelled: { label: 'Cancelled', tone: 'danger' },
};

const BonusRow: React.FC<{ bonus: Bonus; employeeName: string }> = ({ bonus, employeeName }) => {
  const { pay, cancel } = useBonusActions();
  const status = STATUS[bonus.status];
  const payoutProblem = pay.data?.payoutProblem;

  return (
    <tr>
      <td data-muted>{formatDate(bonus.createdAt)}</td>
      <td>{employeeName}</td>
      <td data-mono>{formatFiat(bonus.amount, bonus.currency)}</td>
      <td data-muted>{bonus.reason ?? '—'}</td>
      <td>
        <Badge tone={status.tone}>{status.label}</Badge>
        {payoutProblem && (
          <div data-below>
            <ProblemNote problem={payoutProblem} />
          </div>
        )}
        {(pay.error || cancel.error) && (
          <div data-below>
            <ErrorNotice error={pay.error ?? cancel.error} />
          </div>
        )}
      </td>
      <td data-right>
        {bonus.status === 'draft' && (
          <div className={s.actions}>
            <Button
              variant="ghost"
              size="sm"
              loading={cancel.isPending}
              onClick={() => cancel.mutate(bonus.id)}
            >
              {!cancel.isPending && <X size={14} />} Cancel
            </Button>
            <Button size="sm" loading={pay.isPending} onClick={() => pay.mutate(bonus.id)}>
              {!pay.isPending && <Send size={14} />} Pay
            </Button>
          </div>
        )}
      </td>
    </tr>
  );
};

export const BonusesPage: React.FC = () => {
  const bonuses = useBonuses();
  const names = useEmployeeNames();
  const [isCreating, setIsCreating] = useState(false);

  return (
    <>
      <PageHeader
        title="Bonuses"
        actions={
          <Button onClick={() => setIsCreating(true)}>
            <Plus size={16} /> New bonus
          </Button>
        }
      />
      <QueryState query={bonuses} errorTitle="Bonuses are not loaded">
        {(list) => (
          <TableCard isEmpty={list.length === 0} empty="No bonuses yet">
            <thead>
              <tr>
                <th>Created</th>
                <th>Employee</th>
                <th>Amount</th>
                <th>Reason</th>
                <th>Status</th>
                <th data-right>Actions</th>
              </tr>
            </thead>
            <tbody>
              {list.map((bonus) => (
                <BonusRow
                  key={bonus.id}
                  bonus={bonus}
                  employeeName={names.get(bonus.employeeId) ?? '—'}
                />
              ))}
            </tbody>
          </TableCard>
        )}
      </QueryState>
      {isCreating && <NewBonusModal onClose={() => setIsCreating(false)} />}
    </>
  );
};
