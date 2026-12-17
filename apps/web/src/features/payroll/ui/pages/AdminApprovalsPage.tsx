// src/features/payroll/presentation/pages/AdminApprovalsPage.tsx
import React, { useState } from 'react';
import { CheckCircle2, RotateCcw, ShieldCheck } from 'lucide-react';
import { formatCoins } from '../../../../shared/domain/money';
import { PasswordPromptModal } from '../../../../shared/ui/Modal';
import { Badge, Banner, Button, Card } from '../../../../shared/ui/primitives';
import { TazAmount } from '../../../../shared/ui/ZcashWidgets';
import { allocatePayrollLines, PeriodStatus } from '../../domain/allocate';
import { ReturnPeriodModal } from '../components/ReturnPeriodModal';
import { useApprovalActions, usePayrollApprovals } from '../hooks/usePayrollApprovals';

const STATUS_MAP: Record<PeriodStatus, { label: string; tone: 'amber' | 'emerald' | 'rose' | 'neutral' }> = {
  draft: { label: 'Draft', tone: 'neutral' },
  pending_approval: { label: 'Pending approval', tone: 'amber' },
  approved: { label: 'Approved', tone: 'emerald' },
  returned: { label: 'Returned to accountant', tone: 'rose' },
  executing: { label: 'In progress', tone: 'amber' },
  paid: { label: 'Paid', tone: 'emerald' },
};

export const AdminApprovalsPage: React.FC = () => {
  const { data: periods, isLoading, error } = usePayrollApprovals();
  const { approve, returnToAccountant } = useApprovalActions();

  const [approveTargetId, setApproveTargetId] = useState<string | null>(null);
  const [returnTargetId, setReturnTargetId] = useState<string | null>(null);

  if (isLoading) {
    return <div className="h-48 animate-pulse rounded-2xl bg-[#111927]" />;
  }

  if (error) {
    return <Banner tone="error">Failed to load payrolls for approval.</Banner>;
  }

  const approveTarget = periods?.find((p) => p.id === approveTargetId) ?? null;
  const returnTarget = periods?.find((p) => p.id === returnTargetId) ?? null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Payroll approvals</h1>
        <p className="text-sm text-gray-400">
          Review the accountant's calculation and confirm payouts with the master password (Option A)
        </p>
      </div>

      {!periods || periods.length === 0 ? (
        <Card className="p-10 text-center text-sm text-gray-400">
          No payrolls awaiting approval.
        </Card>
      ) : (
        periods.map((period) => {
          const calc = allocatePayrollLines(period.lines, period.accountBalance, period.policy);
          const badge = STATUS_MAP[period.status];
          const isPending = period.status === 'pending_approval';

          return (
            <Card key={period.id} className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2.5">
                    <h2 className="text-lg font-semibold text-white">{period.title}</h2>
                    <Badge tone={badge.tone}>{badge.label}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-gray-400">
                    Prepared by: <span className="text-gray-200">{period.preparedBy}</span> • Rate: 1
                    ZEC = ${period.usdPerZec} ({period.rateSource}) • Shortfall policy:{' '}
                    <span className="text-gray-200">
                      {period.policy === 'full-by-priority' ? 'Full, by priority' : 'Partial'}
                    </span>
                  </p>
                </div>

                {isPending && (
                  <div className="flex gap-2">
                    <Button
                      variant="danger"
                      onClick={() => setReturnTargetId(period.id)}
                    >
                      <RotateCcw className="h-4 w-4" />
                      Return to accountant
                    </Button>
                    <Button onClick={() => setApproveTargetId(period.id)}>
                      <ShieldCheck className="h-4 w-4" />
                      Approve payroll
                    </Button>
                  </div>
                )}
              </div>

              {/* 4 summary cards */}
              <div className="grid gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">Required by payroll</div>
                  <div className="mt-1 text-base font-semibold">
                    <TazAmount amount={calc.totalNeeded} usdPerZec={period.usdPerZec} />
                  </div>
                </div>
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">In account (shielded)</div>
                  <div className="mt-1 text-base font-semibold">
                    <TazAmount amount={period.accountBalance} />
                  </div>
                </div>
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">Sent now</div>
                  <div className="mt-1 font-mono text-base font-semibold text-emerald-400">
                    {formatCoins(calc.totalNow)} TAZ
                  </div>
                </div>
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">Awaiting top-up</div>
                  <div className="mt-1 font-mono text-base font-semibold text-amber-400">
                    {formatCoins(calc.totalLater)} TAZ
                  </div>
                </div>
              </div>

              {calc.shortage > 0n && isPending && (
                <Banner tone="warning" title="Balance does not fully cover payroll">
                  Short by {formatCoins(calc.shortage)} TAZ. On approval, the amounts in the
                  “Now” column are sent on schedule, and the rest automatically after a top-up and 10
                  confirmations.
                </Banner>
              )}

              {period.status === 'approved' && (
                <Banner tone="success" title="Payroll approved">
                  The server will sign and send payouts on schedule with the payslip hash in the memo.
                </Banner>
              )}

              {period.status === 'returned' && period.adminComment && (
                <Banner tone="error" title="Returned to accountant">
                  Comment: {period.adminComment}
                </Banner>
              )}

              {/* Lines table */}
              <div className="overflow-x-auto rounded-xl border border-[#1f2d45]">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#1f2d45] bg-[#0e1522] text-xs uppercase text-gray-400">
                    <tr>
                      <th className="px-4 py-3">Prio.</th>
                      <th className="px-4 py-3">Employee</th>
                      <th className="px-4 py-3">Salary</th>
                      <th className="px-4 py-3">Total TAZ</th>
                      <th className="px-4 py-3">Now</th>
                      <th className="px-4 py-3">Later</th>
                      <th className="px-4 py-3">Window</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1f2d45]">
                    {calc.allocated.map((line) => (
                      <tr key={line.id} className="hover:bg-[#151f30]">
                        <td className="px-4 py-3 font-mono text-xs text-gray-400">#{line.priority}</td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-1.5 font-medium text-white">
                            {line.employeeNick}
                            {line.addressVerified && (
                              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                            )}
                          </div>
                          {line.znsName && (
                            <div className="text-xs text-emerald-300/80">{line.znsName}</div>
                          )}
                        </td>
                        <td className="px-4 py-3 text-gray-300">
                          ${line.fiatSalary.toLocaleString()} {line.fiatCurrency}
                        </td>
                        <td className="px-4 py-3 font-mono text-white">
                          {formatCoins(line.amount)} TAZ
                        </td>
                        <td className="px-4 py-3 font-mono text-emerald-300">
                          {formatCoins(line.now)} TAZ
                        </td>
                        <td className="px-4 py-3 font-mono text-amber-300">
                          {formatCoins(line.later)} TAZ
                        </td>
                        <td className="px-4 py-3 text-xs text-gray-400">{line.payoutWindow}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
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
          onSubmit={(comment) =>
            returnToAccountant.mutateAsync({ id: returnTarget.id, comment })
          }
        />
      )}
    </div>
  );
};