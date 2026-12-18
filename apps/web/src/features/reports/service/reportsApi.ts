// SPDX-License-Identifier: AGPL-3.0-or-later
// Report endpoints of the Zeld API.
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { ReportsGateway } from '../application/ports';

interface TaxReportDto {
  year: number;
  rate_percent: string;
  lines: {
    employee_id: string;
    full_name: string;
    currency: Currency;
    payout_count: number;
    fiat_amount: string;
    amount_zat: number;
    estimated_tax: string;
  }[];
  totals: { currency: Currency; fiat_amount: string; estimated_tax: string }[];
}

interface ForecastDto {
  months: { month: number; need_zat: number; balance_after_zat: number | null }[];
  employees_counted: number;
  months_covered: number | null;
  shortfall_zat: number | null;
}

const toZatoshi = (value: number | null) => (value === null ? null : BigInt(value));

export const reportsApi = (http: HttpClient): ReportsGateway => ({
  getTaxes: async ({ year, ratePercent }) => {
    const query = new URLSearchParams({ year: String(year) });
    if (ratePercent) query.set('rate_percent', ratePercent);
    const dto = await http.get<TaxReportDto>(`/reports/taxes?${query.toString()}`);
    return {
      year: dto.year,
      ratePercent: dto.rate_percent,
      lines: dto.lines.map((line) => ({
        employeeId: line.employee_id,
        fullName: line.full_name,
        currency: line.currency,
        payoutCount: line.payout_count,
        fiatAmount: line.fiat_amount,
        amount: BigInt(line.amount_zat),
        estimatedTax: line.estimated_tax,
      })),
      totals: dto.totals.map((total) => ({
        currency: total.currency,
        fiatAmount: total.fiat_amount,
        estimatedTax: total.estimated_tax,
      })),
    };
  },

  getForecast: async (months) => {
    const dto = await http.get<ForecastDto>(`/reports/forecast?months=${months}`);
    return {
      months: dto.months.map((month) => ({
        month: month.month,
        need: BigInt(month.need_zat),
        balanceAfter: toZatoshi(month.balance_after_zat),
      })),
      employeesCounted: dto.employees_counted,
      monthsCovered: dto.months_covered,
      shortfall: toZatoshi(dto.shortfall_zat),
    };
  },
});
