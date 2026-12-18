// SPDX-License-Identifier: AGPL-3.0-or-later
// Salary settings and payroll period endpoints of the Zeld API.
import { hasCode } from '../../../shared/domain/errors';
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { PayrollGateway } from '../application/ports';
import {
  NotPayableReason,
  PayrollPeriod,
  PeriodPreview,
  PeriodStatus,
  SalarySetting,
} from '../domain/payrollTypes';

interface SalarySettingDto {
  employee_id: string;
  amount: string;
  currency: Currency;
  priority: number;
  payout_date: string;
  payout_time: string;
  timezone: string;
}

interface PeriodDto {
  id: string;
  period_start: string;
  period_end: string;
  status: PeriodStatus;
  approved_at: string | null;
  completed_at: string | null;
  excluded_payee_count: number;
  created_at: string;
  progress: {
    total: number;
    confirmed: number;
    in_progress: number;
    waiting: number;
    failed: number;
  };
  problem: Problem | null;
}

interface PreviewLineDto {
  employee_id: string;
  full_name: string;
  currency: Currency | null;
  fiat_amount: string | null;
  amount_zat: number | null;
  rate: string | null;
  rate_source: string | null;
  network_fee_zat: number | null;
  payable: boolean;
  reason: NotPayableReason | null;
}

interface PreviewDto {
  period: PeriodDto;
  lines: PreviewLineDto[];
  total_fiat_by_currency: Partial<Record<Currency, string>>;
  total_zat: number;
  estimated_fee_zat: number;
  total_with_fees_zat: number;
  payout_count: number;
}

const PERIODS = '/payroll/periods';
const salaryPath = (employeeId: string) => `/payroll/employees/${employeeId}/salary-settings`;
const toZatoshi = (value: number | null) => (value === null ? null : BigInt(value));

const toSalary = (dto: SalarySettingDto): SalarySetting => ({
  employeeId: dto.employee_id,
  amount: dto.amount,
  currency: dto.currency,
  priority: dto.priority,
  payoutDate: dto.payout_date,
  payoutTime: dto.payout_time,
  timezone: dto.timezone,
});

const toPeriod = (dto: PeriodDto): PayrollPeriod => ({
  id: dto.id,
  start: dto.period_start,
  end: dto.period_end,
  status: dto.status,
  approvedAt: dto.approved_at,
  completedAt: dto.completed_at,
  excludedPayeeCount: dto.excluded_payee_count,
  createdAt: dto.created_at,
  progress: {
    total: dto.progress.total,
    confirmed: dto.progress.confirmed,
    inProgress: dto.progress.in_progress,
    waiting: dto.progress.waiting,
    failed: dto.progress.failed,
  },
  problem: dto.problem,
});

const toPreview = (dto: PreviewDto): PeriodPreview => ({
  period: toPeriod(dto.period),
  lines: dto.lines.map((line) => ({
    employeeId: line.employee_id,
    employeeName: line.full_name,
    currency: line.currency,
    salaryAmount: line.fiat_amount,
    amount: toZatoshi(line.amount_zat),
    rate: line.rate,
    rateSource: line.rate_source,
    networkFee: toZatoshi(line.network_fee_zat),
    payable: line.payable,
    reason: line.reason,
  })),
  totalFiat: dto.total_fiat_by_currency,
  total: BigInt(dto.total_zat),
  estimatedFee: BigInt(dto.estimated_fee_zat),
  totalWithFees: BigInt(dto.total_with_fees_zat),
  payoutCount: dto.payout_count,
});

export const payrollApi = (http: HttpClient): PayrollGateway => ({
  getSalary: async (employeeId) => {
    try {
      return toSalary(await http.get<SalarySettingDto>(salaryPath(employeeId)));
    } catch (error) {
      if (hasCode(error, 'salary_setting_not_found')) return null;
      throw error;
    }
  },

  saveSalary: async (setting) => {
    const dto = await http.put<SalarySettingDto>(salaryPath(setting.employeeId), {
      amount: setting.amount,
      currency: setting.currency,
      priority: setting.priority,
      payout_date: setting.payoutDate,
      payout_time: setting.payoutTime,
      timezone: setting.timezone,
    });
    return toSalary(dto);
  },

  listPeriods: async () => (await http.get<PeriodDto[]>(PERIODS)).map(toPeriod),

  createPeriod: async ({ start, end }) =>
    toPeriod(await http.post<PeriodDto>(PERIODS, { period_start: start, period_end: end })),

  previewPeriod: async (periodId) =>
    toPreview(await http.get<PreviewDto>(`${PERIODS}/${periodId}/preview`)),

  approvePeriod: async (periodId) =>
    toPreview(await http.post<PreviewDto>(`${PERIODS}/${periodId}/approve`)),

  processPeriod: async (periodId) => {
    const dto = await http.post<{ period: PeriodDto }>(`${PERIODS}/${periodId}/process`);
    return toPeriod(dto.period);
  },
});
