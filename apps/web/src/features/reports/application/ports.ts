// SPDX-License-Identifier: AGPL-3.0-or-later
// What the reports feature needs from the API.
import { Forecast, TaxParams, TaxReport } from '../domain/reportTypes';

export interface ReportsGateway {
  getTaxes(params: TaxParams): Promise<TaxReport>;
  getForecast(months: number): Promise<Forecast>;
}
