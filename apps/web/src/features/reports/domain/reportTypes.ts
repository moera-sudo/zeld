// SPDX-License-Identifier: AGPL-3.0-or-later
// Planning reports: an estimate of taxes for a year and whether the money lasts for the next payrolls.
import { Zatoshi } from '../../../shared/domain/money';
import { Currency } from '../../../shared/domain/types';

export interface TaxParams {
  year: number;
  // Decimal string, e.g. "10"; empty uses the rate configured on the server
  ratePercent: string;
}

export interface TaxLine {
  employeeId: string;
  fullName: string;
  currency: Currency;
  payoutCount: number;
  fiatAmount: string;
  amount: Zatoshi;
  estimatedTax: string;
}

export interface TaxTotal {
  currency: Currency;
  fiatAmount: string;
  estimatedTax: string;
}

export interface TaxReport {
  year: number;
  ratePercent: string;
  lines: TaxLine[];
  totals: TaxTotal[];
}

export interface ForecastMonth {
  // 1 is the next payroll
  month: number;
  need: Zatoshi;
  // Negative when the money runs out, null when the balance is unknown
  balanceAfter: Zatoshi | null;
}

export interface Forecast {
  months: ForecastMonth[];
  employeesCounted: number;
  // Null when the balance is unknown
  monthsCovered: number | null;
  shortfall: Zatoshi | null;
}

export const FORECAST_MONTHS = [3, 6, 12] as const;
export const REPORT_YEARS = 5;

export const isValidRate = (value: string): boolean =>
  value === '' || (/^\d{1,3}(\.\d{1,2})?$/.test(value) && Number(value) <= 100);
