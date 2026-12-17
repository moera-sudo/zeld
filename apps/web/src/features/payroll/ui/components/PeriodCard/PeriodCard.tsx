// SPDX-License-Identifier: AGPL-3.0-or-later
// One payroll period with its state and the next step: approve a draft, then send the payouts.
import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Send, ShieldCheck } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatDate, formatDateTime } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { PayrollPeriod, PeriodStatus } from '../../../domain/payrollTypes';
import { usePeriodActions, usePeriodPreview } from '../../hooks/usePayroll';
import { PeriodPreview } from '../PeriodPreview/PeriodPreview';
import s from './PeriodCard.module.css';

const STATUS: Record<PeriodStatus, { label: string; tone: BadgeTone }> = {
  draft: { label: 'Draft', tone: 'neutral' },
  approved: { label: 'Approved', tone: 'info' },
  processing: { label: 'Sending', tone: 'warning' },
  completed: { label: 'Paid', tone: 'success' },
  partial: { label: 'Partially paid', tone: 'danger' },
};

const describe = (period: PayrollPeriod): string => {
  const parts = [`Created ${formatDateTime(period.createdAt)}`];
  if (period.approvedAt) parts.push(`approved ${formatDateTime(period.approvedAt)}`);
  if (period.completedAt) parts.push(`finished ${formatDateTime(period.completedAt)}`);
  if (period.excludedPayeeCount > 0) parts.push(`${period.excludedPayeeCount} excluded`);
  return parts.join(' • ');
};

export const PeriodCard: React.FC<{ period: PayrollPeriod }> = ({ period }) => {
  const [isOpen, setIsOpen] = useState(period.status === 'draft');
  const preview = usePeriodPreview(period.id, isOpen);
  const { approve, process } = usePeriodActions();
  const status = STATUS[period.status];
  const canSend = period.status === 'approved' || period.status === 'processing';
  const error = approve.error ?? process.error;

  return (
    <Card
      title={
        <span className={s.title}>
          {formatDate(period.start)} – {formatDate(period.end)}
          <Badge tone={status.tone}>{status.label}</Badge>
        </span>
      }
      description={describe(period)}
      actions={
        <>
          <Button variant="ghost" onClick={() => setIsOpen((value) => !value)}>
            {isOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            Calculation
          </Button>
          {period.status === 'draft' && (
            <Button loading={approve.isPending} onClick={() => approve.mutate(period.id)}>
              {!approve.isPending && <ShieldCheck size={16} />}
              Approve
            </Button>
          )}
          {canSend && (
            <Button loading={process.isPending} onClick={() => process.mutate(period.id)}>
              {!process.isPending && <Send size={16} />}
              {period.status === 'processing' ? 'Continue sending' : 'Send payouts'}
            </Button>
          )}
        </>
      }
    >
      <div className={s.body}>
        {period.status === 'draft' && (
          <Notice tone="info">
            The draft uses the live rate. Approving fixes the rate and the amounts and needs your
            password.
          </Notice>
        )}
        {period.status === 'partial' && (
          <Notice tone="warning" title="Some payouts are not sent">
            Check them on the Payouts page and retry after topping up the wallet.
          </Notice>
        )}
        {error && <Notice tone="error">{getErrorMessage(error)}</Notice>}
        {isOpen && (
          <QueryState query={preview} errorTitle="The calculation is not available">
            {(data) => <PeriodPreview preview={data} />}
          </QueryState>
        )}
      </div>
    </Card>
  );
};
