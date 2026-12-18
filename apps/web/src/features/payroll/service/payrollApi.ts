// SPDX-License-Identifier: AGPL-3.0-or-later
// Salary settings and payroll period endpoints of the Zeld API.
import { hasCode } from '../../../shared/domain/errors';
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
}

interface PreviewLineDto {
  employee_id: string;
  employee_name: string;
  currency: Currency | null;
  salary_amount: string | null;
  zec_amount_zatoshi: number | null;
  rate_fiat_per_zec: string | null;
  rate_source: string | null;
  network_fee_zatoshi: number | null;
  payable: boolean;
  reason: NotPayableReason | null;
}

interface PreviewDto {
  period: PeriodDto;
  lines: PreviewLineDto[];
  total_fiat_by_currency: Partial<Record<Currency, string>>;
  total_zatoshi: number;
  estimated_fee_zatoshi: number;
  total_with_fees_zatoshi: number;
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
});

const toPreview = (dto: PreviewDto): PeriodPreview => ({
  period: toPeriod(dto.period),
  lines: dto.lines.map((line) => ({
    employeeId: line.employee_id,
    employeeName: line.employee_name,
    currency: line.currency,
    salaryAmount: line.salary_amount,
    amount: toZatoshi(line.zec_amount_zatoshi),
    rate: line.rate_fiat_per_zec,
    rateSource: line.rate_source,
    networkFee: toZatoshi(line.network_fee_zatoshi),
    payable: line.payable,
    reason: line.reason,
  })),
  totalFiat: dto.total_fiat_by_currency,
  total: BigInt(dto.total_zatoshi),
  estimatedFee: BigInt(dto.estimated_fee_zatoshi),
  totalWithFees: BigInt(dto.total_with_fees_zatoshi),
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
      // The API needs seconds, a time input gives only hours and minutes
      payout_time: setting.payoutTime.length === 5 ? `${setting.payoutTime}:00` : setting.payoutTime,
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
