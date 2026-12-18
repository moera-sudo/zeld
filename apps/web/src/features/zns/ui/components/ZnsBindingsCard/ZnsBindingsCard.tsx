// SPDX-License-Identifier: AGPL-3.0-or-later
// Zcash names of the team and a check whether any of them now points to another address.
import React from 'react';
import { RefreshCw } from 'lucide-react';
import { formatDateTime } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import { useEmployeeNames } from '../../../../users';
import { ZnsRefreshResult, ZnsStatus } from '../../../domain/znsTypes';
import { useZnsBindings, useZnsRefresh } from '../../hooks/useZns';
import s from './ZnsBindingsCard.module.css';

const STATUS: Record<ZnsStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Waiting for the code', tone: 'warning' },
  active: { label: 'Linked', tone: 'success' },
  changed: { label: 'Address changed', tone: 'danger' },
};

const names = (count: number) => (count === 1 ? '1 name' : `${count} names`);

const describe = ({ checked, changed, failed }: ZnsRefreshResult): string =>
  [
    `Checked ${names(checked)}.`,
    changed > 0 && `${names(changed)} now point to another address.`,
    failed > 0 && `${names(failed)} could not be checked, try again later.`,
    changed === 0 && failed === 0 && 'Nothing has changed.',
  ]
    .filter(Boolean)
    .join(' ');

export const ZnsBindingsCard: React.FC = () => {
  const { data: bindings } = useZnsBindings();
  const refresh = useZnsRefresh();
  const employeeNames = useEmployeeNames();

  // Nobody uses a Zcash name, so there is nothing to show
  if (!bindings?.length) return null;

  return (
    <div className={s.wrap}>
      <TableCard
        title="Zcash names"
        actions={
          <Button variant="secondary" loading={refresh.isPending} onClick={() => refresh.mutate()}>
            {!refresh.isPending && <RefreshCw size={16} />} Check for changes
          </Button>
        }
      >
        <thead>
          <tr>
            <th>Employee</th>
            <th>Name</th>
            <th>Status</th>
            <th>Checked</th>
          </tr>
        </thead>
        <tbody>
          {bindings.map((binding) => (
            <tr key={binding.employeeId}>
              <td>{employeeNames.get(binding.employeeId) ?? '—'}</td>
              <td data-mono>{binding.name}</td>
              <td>
                <Badge tone={STATUS[binding.status].tone}>{STATUS[binding.status].label}</Badge>
                {binding.problem && (
                  <div data-below>
                    <ProblemNote problem={binding.problem} />
                  </div>
                )}
              </td>
              <td data-muted>{formatDateTime(binding.checkedAt)}</td>
            </tr>
          ))}
        </tbody>
      </TableCard>
      {refresh.data && <Notice tone="info">{describe(refresh.data)}</Notice>}
      <ErrorNotice error={refresh.error} />
    </div>
  );
};
