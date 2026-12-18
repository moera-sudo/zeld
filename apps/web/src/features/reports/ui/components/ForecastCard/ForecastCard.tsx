// SPDX-License-Identifier: AGPL-3.0-or-later
// Whether the money on the company wallet lasts for the next payrolls.
import React, { useState } from 'react';
import { formatCoins } from '../../../../../shared/domain/money';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { Table } from '../../../../../shared/ui/Table/Table';
import { Forecast, FORECAST_MONTHS } from '../../../domain/reportTypes';
import { useForecast } from '../../hooks/useReports';
import s from '../reportCard.module.css';

const payrollName = (month: number) => (month === 1 ? 'Next payroll' : `In ${month} months`);
const months = (count: number) => (count === 1 ? '1 month' : `${count} months`);

const Summary: React.FC<{ forecast: Forecast; horizon: number }> = ({ forecast, horizon }) => {
  if (forecast.monthsCovered === null) {
    return (
      <Notice tone="warning">
        The balance is not known right now, so only the needed amounts are shown.
      </Notice>
    );
  }
  if (forecast.shortfall && forecast.shortfall > 0n) {
    return (
      <Notice tone="warning" title={`The money lasts for ${months(forecast.monthsCovered)}`}>
        Top up {formatCoins(forecast.shortfall, 4)} TAZ to pay everyone for {months(horizon)}.
      </Notice>
    );
  }
  return <Notice tone="success">The money lasts for all {months(horizon)}.</Notice>;
};

export const ForecastCard: React.FC = () => {
  const [horizon, setHorizon] = useState<number>(FORECAST_MONTHS[0]);
  const forecast = useForecast(horizon);

  return (
    <Card
      title="Forecast"
      description="How long the money on the company wallet lasts, with today's salaries and ZEC price."
    >
      <div className={s.filters}>
        <SelectField
          label="Period"
          value={horizon}
          onChange={(e) => setHorizon(Number(e.target.value))}
        >
          {FORECAST_MONTHS.map((value) => (
            <option key={value} value={value}>
              {months(value)}
            </option>
          ))}
        </SelectField>
      </div>
      <QueryState query={forecast} errorTitle="The forecast is not available">
        {(data) =>
          data.employeesCounted === 0 ? (
            <p className={s.empty}>Nobody has a salary yet</p>
          ) : (
            <>
              <Summary forecast={data} horizon={horizon} />
              <Table bordered>
                <thead>
                  <tr>
                    <th>Payroll</th>
                    <th data-right>Needed, TAZ</th>
                    <th data-right>Left after, TAZ</th>
                  </tr>
                </thead>
                <tbody>
                  {data.months.map((month) => (
                    <tr key={month.month}>
                      <td>{payrollName(month.month)}</td>
                      <td data-right data-mono>
                        {formatCoins(month.need, 4)}
                      </td>
                      <td
                        data-right
                        data-mono
                        className={
                          month.balanceAfter !== null && month.balanceAfter < 0n
                            ? s.negative
                            : undefined
                        }
                      >
                        {month.balanceAfter === null ? '—' : formatCoins(month.balanceAfter, 4)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </>
          )
        }
      </QueryState>
    </Card>
  );
};
