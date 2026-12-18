// SPDX-License-Identifier: AGPL-3.0-or-later
// Salary settings of an employee and payroll periods with their calculation.
import { z } from 'zod';
import { Zatoshi } from '../../../shared/domain/money';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';

export interface SalarySetting {
  employeeId: string;
  // Decimal string, e.g. "1250.50", so no precision is lost
  amount: string;
  currency: Currency;
  // 1 is paid first when the balance is not enough
  priority: number;
  // Local date and time of the payout window in the given time zone
  payoutDate: string;
  payoutTime: string;
  timezone: string;
}

export type PeriodStatus = 'draft' | 'approved' | 'processing' | 'completed' | 'partial';

// Payouts of a period by state
export interface PeriodProgress {
  total: number;
  confirmed: number;
  // Sent and waiting for the network
  inProgress: number;
  // Not sent yet: they wait for money, the wallet or the employee
  waiting: number;
  failed: number;
}

export interface PayrollPeriod {
  id: string;
  start: string;
  end: string;
  status: PeriodStatus;
  approvedAt: string | null;
  completedAt: string | null;
  excludedPayeeCount: number;
  createdAt: string;
  progress: PeriodProgress;
  // The main reason why the period does not move on
  problem: Problem | null;
}

// While payouts go out, the period is asked again to show the progress
export const isPeriodMoving = (period: PayrollPeriod): boolean =>
  period.status === 'approved' || period.status === 'processing';

export type NotPayableReason =
  | 'salary_not_configured'
  | 'employee_not_active'
  | 'verified_address_missing'
  | 'company_wallet_not_initialized';

export interface PreviewLine {
  employeeId: string;
  employeeName: string;
  currency: Currency | null;
  salaryAmount: string | null;
  amount: Zatoshi | null;
  rate: string | null;
  rateSource: string | null;
  networkFee: Zatoshi | null;
  payable: boolean;
  reason: NotPayableReason | null;
}

export interface PeriodPreview {
  period: PayrollPeriod;
  lines: PreviewLine[];
  totalFiat: Partial<Record<Currency, string>>;
  total: Zatoshi;
  estimatedFee: Zatoshi;
  totalWithFees: Zatoshi;
  payoutCount: number;
}

export interface NewPeriod {
  start: string;
  end: string;
}

export const MAX_PRIORITY = 1000;

// The same limits as in the API
export const salarySettingSchema = z.object({
  amount: z
    .string()
    .trim()
    .regex(/^\d{1,16}(\.\d{1,2})?$/, 'Enter an amount with at most 2 decimals')
    .refine((value) => Number(value) > 0, 'The amount must be greater than zero'),
  currency: z.enum(['USD', 'KZT']),
  priority: z
    .number({ message: 'Enter a number' })
    .int('Enter a whole number')
    .min(1, 'From 1')
    .max(MAX_PRIORITY, `Up to ${MAX_PRIORITY}`),
});

// TODO: payout windows are not decided yet, the API still needs a moment in the future
const PAYOUT_TIME = '09:00:00';
const DAY_MS = 24 * 60 * 60 * 1000;

// Tomorrow 09:00 in the given time zone, so the moment is always in the future there
export function nextPayoutMoment(
  timezone: string,
): Pick<SalarySetting, 'payoutDate' | 'payoutTime'> {
  // en-CA formats a date as YYYY-MM-DD
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: timezone }).format(new Date());
  const tomorrow = new Date(Date.parse(`${today}T00:00:00Z`) + DAY_MS).toISOString().slice(0, 10);
  return { payoutDate: tomorrow, payoutTime: PAYOUT_TIME };
}

export const newPeriodSchema = z
  .object({
    start: z.string().min(1, 'Choose the first day'),
    end: z.string().min(1, 'Choose the last day'),
  })
  .refine(({ start, end }) => !start || !end || end >= start, {
    path: ['end'],
    message: 'The last day must not be earlier than the first one',
  });
