// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { CheckCircle2, RotateCcw, ShieldCheck } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { PasswordPromptModal } from '../../../../../shared/ui/PasswordPromptModal/PasswordPromptModal';
import { Skeleton } from '../../../../../shared/ui/Skeleton/Skeleton';
import { Table } from '../../../../../shared/ui/Table/Table';
import { TazAmount } from '../../../../../shared/ui/TazAmount/TazAmount';
import { allocatePayrollLines, PeriodStatus } from '../../../domain/allocate';
import { ReturnPeriodModal } from '../../components/ReturnPeriodModal/ReturnPeriodModal';
import { useApprovalActions, usePayrollApprovals } from '../../hooks/usePayrollApprovals';
import s from './AdminApprovalsPage.module.css';

const STATUS_MAP: Record<PeriodStatus, { label: string; tone: BadgeTone }> = {
  draft: { label: 'Draft', tone: 'neutral' },
  pending_approval: { label: 'Pending approval', tone: 'warning' },
  approved: { label: 'Approved', tone: 'success' },
  returned: { label: 'Returned to accountant', tone: 'danger' },
  executing: { label: 'In progress', tone: 'warning' },
  paid: { label: 'Paid', tone: 'success' },
};

const PAGE_TITLE = 'Payroll approvals';
const PAGE_DESCRIPTION =
  "Review the accountant's calculation and confirm payouts with the master password (Option A)";

export const AdminApprovalsPage: React.FC = () => {
  const { data: periods, isLoading, error } = usePayrollApprovals();
  const { approve, returnToAccountant } = useApprovalActions();

  const [approveTargetId, setApproveTargetId] = useState<string | null>(null);
  const [returnTargetId, setReturnTargetId] = useState<string | null>(null);

  if (isLoading) return <Skeleton />;

  if (error) {
    return <Notice tone="error">Failed to load payrolls for approval.</Notice>;
  }

  const approveTarget = periods?.find((p) => p.id === approveTargetId) ?? null;
  const returnTarget = periods?.find((p) => p.id === returnTargetId) ?? null;

  return (
    <>
      <PageHeader title={PAGE_TITLE} description={PAGE_DESCRIPTION} />

      {!periods || periods.length === 0 ? (
        <Card>
          <p className={s.empty}>No payrolls awaiting approval.</p>
        </Card>
      ) : (
        periods.map((period) => {
          const calc = allocatePayrollLines(period.lines, period.accountBalance, period.policy);
          const badge = STATUS_MAP[period.status];
          const isPending = period.status === 'pending_approval';

          return (
            <Card
              key={period.id}
              title={
                <span className={s.periodTitle}>
                  {period.title}
                  <Badge tone={badge.tone}>{badge.label}</Badge>
                </span>
              }
              description={
                <>
                  Prepared by: <b className={s.strong}>{period.preparedBy}</b> • Rate: 1 ZEC = $
                  {period.usdPerZec} ({period.rateSource}) • Shortfall policy:{' '}
                  <b className={s.strong}>
                    {period.policy === 'full-by-priority' ? 'Full, by priority' : 'Partial'}
                  </b>
                </>
              }
              actions={
                isPending && (
                  <>
                    <Button variant="danger" onClick={() => setReturnTargetId(period.id)}>
                      <RotateCcw size={16} />
                      Return to accountant
                    </Button>
                    <Button onClick={() => setApproveTargetId(period.id)}>
                      <ShieldCheck size={16} />
                      Approve payroll
                    </Button>
                  </>
                )
              }
            >
              <div className={s.stats}>
                <div className={s.stat}>
                  <span className={s.statLabel}>Required by payroll</span>
                  <TazAmount amount={calc.totalNeeded} usdPerZec={period.usdPerZec} />
                </div>
                <div className={s.stat}>
                  <span className={s.statLabel}>In account (shielded)</span>
                  <TazAmount amount={period.accountBalance} />
                </div>
                <div className={s.stat}>
                  <span className={s.statLabel}>Sent now</span>
                  <span className={`${s.statValue} ${s.now}`}>{formatCoins(calc.totalNow)} TAZ</span>
                </div>
                <div className={s.stat}>
                  <span className={s.statLabel}>Awaiting top-up</span>
                  <span className={`${s.statValue} ${s.later}`}>
                    {formatCoins(calc.totalLater)} TAZ
                  </span>
                </div>
              </div>

              {calc.shortage > 0n && isPending && (
                <Notice tone="warning" title="Balance does not fully cover payroll">
                  Short by {formatCoins(calc.shortage)} TAZ. On approval, the amounts in the “Now”
                  column are sent on schedule, and the rest automatically after a top-up and 10
                  confirmations.
                </Notice>
              )}

              {period.status === 'approved' && (
                <Notice tone="success" title="Payroll approved">
                  The server will sign and send payouts on schedule with the payslip hash in the
                  memo.
                </Notice>
              )}

              {period.status === 'returned' && period.adminComment && (
                <Notice tone="error" title="Returned to accountant">
                  Comment: {period.adminComment}
                </Notice>
              )}

              <Table bordered>
                <thead>
                  <tr>
                    <th>Prio.</th>
                    <th>Employee</th>
                    <th>Salary</th>
                    <th>Total TAZ</th>
                    <th>Now</th>
                    <th>Later</th>
                    <th>Window</th>
                  </tr>
                </thead>
                <tbody>
                  {calc.allocated.map((line) => (
                    <tr key={line.id}>
                      <td className={s.muted}>#{line.priority}</td>
                      <td>
                        <span className={s.employee}>
                          {line.employeeNick}
                          {line.addressVerified && (
                            <CheckCircle2 size={14} className={s.verified} />
                          )}
                        </span>
                        {line.znsName && <span className={s.zns}>{line.znsName}</span>}
                      </td>
                      <td>
                        ${line.fiatSalary.toLocaleString()} {line.fiatCurrency}
                      </td>
                      <td className={s.mono}>{formatCoins(line.amount)} TAZ</td>
                      <td className={`${s.mono} ${s.now}`}>{formatCoins(line.now)} TAZ</td>
                      <td className={`${s.mono} ${s.later}`}>{formatCoins(line.later)} TAZ</td>
                      <td className={s.muted}>{line.payoutWindow}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </Card>
          );
        })
      )}

      {approveTarget && (
        <PasswordPromptModal
          open={Boolean(approveTarget)}
          onClose={() => setApproveTargetId(null)}
          title="Approve payroll"
          actionSummary={`Approve “${approveTarget.title}” (${approveTarget.lines.length} recipients, total ${formatCoins(
            allocatePayrollLines(
              approveTarget.lines,
              approveTarget.accountBalance,
              approveTarget.policy,
            ).totalNeeded,
          )} TAZ).`}
          confirmLabel="Confirm and approve"
          onConfirm={(password) => approve.mutateAsync({ id: approveTarget.id, password })}
        />
      )}

      {returnTarget && (
        <ReturnPeriodModal
          open={Boolean(returnTarget)}
          periodTitle={returnTarget.title}
          onClose={() => setReturnTargetId(null)}
          onSubmit={(comment) => returnToAccountant.mutateAsync({ id: returnTarget.id, comment })}
        />
      )}
    </>
  );
};
