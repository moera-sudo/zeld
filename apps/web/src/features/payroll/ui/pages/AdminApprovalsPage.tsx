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
  draft: { label: 'Черновик', tone: 'neutral' },
  pending_approval: { label: 'Ожидает одобрения', tone: 'amber' },
  approved: { label: 'Одобрена', tone: 'emerald' },
  returned: { label: 'Возвращена бухгалтеру', tone: 'rose' },
  executing: { label: 'Выполняется', tone: 'amber' },
  paid: { label: 'Выплачена', tone: 'emerald' },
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
    return <Banner tone="error">Не удалось загрузить ведомости на одобрение.</Banner>;
  }

  const approveTarget = periods?.find((p) => p.id === approveTargetId) ?? null;
  const returnTarget = periods?.find((p) => p.id === returnTargetId) ?? null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Одобрение ведомостей</h1>
        <p className="text-sm text-gray-400">
          Проверьте расчёт бухгалтера и подтвердите запуск выплат мастер-паролем (Вариант A)
        </p>
      </div>

      {!periods || periods.length === 0 ? (
        <Card className="p-10 text-center text-sm text-gray-400">
          Нет ведомостей, ожидающих одобрения.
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
                    Подготовил: <span className="text-gray-200">{period.preparedBy}</span> • Курс: 1
                    ZEC = ${period.usdPerZec} ({period.rateSource}) • Политика при нехватке:{' '}
                    <span className="text-gray-200">
                      {period.policy === 'full-by-priority' ? 'Целиком по приоритету' : 'Частично'}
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
                      Вернуть бухгалтеру
                    </Button>
                    <Button onClick={() => setApproveTargetId(period.id)}>
                      <ShieldCheck className="h-4 w-4" />
                      Одобрить ведомость
                    </Button>
                  </div>
                )}
              </div>

              {/* 4 карточки сводки */}
              <div className="grid gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">Нужно по ведомости</div>
                  <div className="mt-1 text-base font-semibold">
                    <TazAmount amount={calc.totalNeeded} usdPerZec={period.usdPerZec} />
                  </div>
                </div>
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">На счёте (shielded)</div>
                  <div className="mt-1 text-base font-semibold">
                    <TazAmount amount={period.accountBalance} />
                  </div>
                </div>
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">Уйдёт сразу</div>
                  <div className="mt-1 font-mono text-base font-semibold text-emerald-400">
                    {formatCoins(calc.totalNow)} TAZ
                  </div>
                </div>
                <div className="rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3.5">
                  <div className="text-xs text-gray-400">Ждёт пополнения</div>
                  <div className="mt-1 font-mono text-base font-semibold text-amber-400">
                    {formatCoins(calc.totalLater)} TAZ
                  </div>
                </div>
              </div>

              {calc.shortage > 0n && isPending && (
                <Banner tone="warning" title="Неполное покрытие баланса">
                  Не хватает {formatCoins(calc.shortage)} TAZ. При одобрении суммы из колонки
                  «Сейчас» уйдут по расписанию, а остаток — автоматически после пополнения и 10
                  подтверждений.
                </Banner>
              )}

              {period.status === 'approved' && (
                <Banner tone="success" title="Ведомость одобрена">
                  Сервер подпишет и отправит выплаты по расписанию с хешем расчётного листа в memo.
                </Banner>
              )}

              {period.status === 'returned' && period.adminComment && (
                <Banner tone="error" title="Возвращено бухгалтеру">
                  Комментарий: {period.adminComment}
                </Banner>
              )}

              {/* Таблица строк */}
              <div className="overflow-x-auto rounded-xl border border-[#1f2d45]">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#1f2d45] bg-[#0e1522] text-xs uppercase text-gray-400">
                    <tr>
                      <th className="px-4 py-3">Приор.</th>
                      <th className="px-4 py-3">Сотрудник</th>
                      <th className="px-4 py-3">Оклад</th>
                      <th className="px-4 py-3">Всего TAZ</th>
                      <th className="px-4 py-3">Сейчас</th>
                      <th className="px-4 py-3">Потом</th>
                      <th className="px-4 py-3">Окно</th>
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
          title="Одобрение ведомости"
          actionSummary={`Одобрить «${approveTarget.title}» (${approveTarget.lines.length} получателей, всего ${formatCoins(
            allocatePayrollLines(
              approveTarget.lines,
              approveTarget.accountBalance,
              approveTarget.policy,
            ).totalNeeded,
          )} TAZ).`}
          confirmLabel="Подтвердить и одобрить"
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