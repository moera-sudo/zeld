// SPDX-License-Identifier: AGPL-3.0-or-later
// One payroll period with its state and the next step: approve a draft, then send the payouts.
import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Send, ShieldCheck } from 'lucide-react';
import { formatDate, formatDateTime } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { AuditPackageButton } from '../../../../documents';
import { PayrollPeriod, PeriodStatus } from '../../../domain/payrollTypes';
import { usePeriodActions, usePeriodPreview } from '../../hooks/usePayroll';
import { PeriodPreview } from '../PeriodPreview/PeriodPreview';
import { PeriodProgress } from '../PeriodProgress/PeriodProgress';
import s from './PeriodCard.module.css';

const STATUS: Record<PeriodStatus, { label: string; tone: BadgeTone }> = {
  draft: { label: 'Draft', tone: 'neutral' },
  approved: { label: 'Approved', tone: 'info' },
  processing: { label: 'Sending', tone: 'warning' },
  completed: { label: 'Paid', tone: 'success' },
  partial: { label: 'Partially paid', tone: 'danger' },
};

const employees = (count: number) => (count === 1 ? '1 employee was' : `${count} employees were`);

export const PeriodCard: React.FC<{ period: PayrollPeriod }> = ({ period }) => {
  const [isOpen, setIsOpen] = useState(period.status === 'draft');
  const preview = usePeriodPreview(period.id, isOpen);
  const { approve, process } = usePeriodActions();
  const status = STATUS[period.status];
  // A sending period goes on by itself: the scheduler continues it every minute
  const canSend = period.status === 'approved';
  const error = approve.error ?? process.error;

  return (
    <Card
      title={
        <span className={s.title}>
          {formatDate(period.start)} – {formatDate(period.end)}
          <Badge tone={status.tone}>{status.label}</Badge>
        </span>
      }
      actions={
        <>
          <Button variant="ghost" onClick={() => setIsOpen((value) => !value)}>
            {isOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            Calculation
          </Button>
          {period.status !== 'draft' && (
            <AuditPackageButton
              periodId={period.id}
              fileName={`audit-${period.start}-${period.end}.zip`}
            />
          )}
          {period.status === 'draft' && (
            <Button loading={approve.isPending} onClick={() => approve.mutate(period.id)}>
              {!approve.isPending && <ShieldCheck size={16} />}
              Approve
            </Button>
          )}
          {canSend && (
            <Button loading={process.isPending} onClick={() => process.mutate(period.id)}>
              {!process.isPending && <Send size={16} />}
              Send payouts
            </Button>
          )}
        </>
      }
    >
      <div className={s.body}>
        <PeriodProgress progress={period.progress} />
        {period.status === 'approved' && period.payoutStartsAt && (
          <span className={s.startsAt}>
            Payouts start {formatDateTime(period.payoutStartsAt)}, or send them now
          </span>
        )}
        {period.problem && <ProblemNote problem={period.problem} />}
        {/* A partial period has failed payouts, or employees left out at approval, or both */}
        {period.status === 'partial' && period.progress.failed > 0 && (
          <Notice tone="warning">Some payouts failed, retry them on the Payouts page.</Notice>
        )}
        {period.excludedCount > 0 && period.status !== 'draft' && (
          <Notice tone="warning">
            {employees(period.excludedCount)} not paid: no confirmed address at approval.
          </Notice>
        )}
        <ErrorNotice error={error} />
        {isOpen && (
          <QueryState query={preview} errorTitle="The calculation is not available">
            {(data) => <PeriodPreview preview={data} />}
          </QueryState>
        )}
      </div>
    </Card>
  );
};
