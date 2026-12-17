// SPDX-License-Identifier: AGPL-3.0-or-later
// Calculation of a period: who is paid how much in TAZ at which rate, and who is skipped and why.
import React from 'react';
import { CheckCircle2 } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatFiat } from '../../../../../shared/lib/format';
import { Table } from '../../../../../shared/ui/Table/Table';
import { TazAmount } from '../../../../../shared/ui/TazAmount/TazAmount';
import { NotPayableReason, PeriodPreview as Preview } from '../../../domain/payrollTypes';
import s from './PeriodPreview.module.css';

const REASONS: Record<NotPayableReason, string> = {
  salary_not_configured: 'Salary is not set',
  employee_not_active: 'Employee is not active',
  verified_address_missing: 'No confirmed address',
  company_wallet_not_initialized: 'Company wallet is not ready',
};

const Stat: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className={s.stat}>
    <span className={s.statLabel}>{label}</span>
    {children}
  </div>
);

export const PeriodPreview: React.FC<{ preview: Preview }> = ({ preview }) => {
  const fiatTotals = Object.entries(preview.totalFiat)
    .map(([currency, amount]) => formatFiat(amount, currency))
    .join(' + ');

  return (
    <div className={s.preview}>
      <div className={s.stats}>
        <Stat label="Salaries">
          <span className={s.statValue}>{fiatTotals || '—'}</span>
        </Stat>
        <Stat label="To send">
          <TazAmount amount={preview.total} decimals={4} />
        </Stat>
        <Stat label="Network fees, estimate">
          <TazAmount amount={preview.estimatedFee} decimals={8} />
        </Stat>
        <Stat label={`Total for ${preview.payoutCount} payouts`}>
          <TazAmount amount={preview.totalWithFees} decimals={4} />
        </Stat>
      </div>

      <Table bordered>
        <thead>
          <tr>
            <th>Employee</th>
            <th>Salary</th>
            <th>Rate per ZEC</th>
            <th>Amount</th>
            <th>Fee</th>
          </tr>
        </thead>
        <tbody>
          {preview.lines.map((line) => (
            <tr key={line.employeeId}>
              <td>
                <span className={s.employee}>
                  {line.employeeName}
                  {line.payable && <CheckCircle2 size={14} className={s.verified} />}
                </span>
                {line.reason && <span className={s.reason}>{REASONS[line.reason]}</span>}
              </td>
              <td className={s.mono}>
                {line.salaryAmount && line.currency
                  ? formatFiat(line.salaryAmount, line.currency)
                  : '—'}
              </td>
              <td className={s.muted}>
                {line.rate && line.currency ? formatFiat(line.rate, line.currency) : '—'}
                {line.rateSource && ` • ${line.rateSource}`}
              </td>
              <td className={s.mono}>
                {line.amount === null ? '—' : `${formatCoins(line.amount, 4)} TAZ`}
              </td>
              <td className={s.mono}>
                {line.networkFee === null ? '—' : `${formatCoins(line.networkFee, 8)} TAZ`}
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
};
