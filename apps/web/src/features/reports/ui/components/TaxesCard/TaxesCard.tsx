// SPDX-License-Identifier: AGPL-3.0-or-later
// Rough estimate of taxes on the salaries paid in a year, with one flat rate.
import React, { useState } from 'react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatFiat } from '../../../../../shared/lib/format';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { Table } from '../../../../../shared/ui/Table/Table';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { isValidRate, REPORT_YEARS } from '../../../domain/reportTypes';
import { useTaxReport } from '../../hooks/useReports';
import s from '../reportCard.module.css';

const THIS_YEAR = new Date().getFullYear();
const YEARS = Array.from({ length: REPORT_YEARS }, (_, index) => THIS_YEAR - index);

export const TaxesCard: React.FC = () => {
  const [year, setYear] = useState(THIS_YEAR);
  const [rate, setRate] = useState('');
  // A half-typed rate keeps the last valid report on the screen
  const [appliedRate, setAppliedRate] = useState('');
  const report = useTaxReport({ year, ratePercent: appliedRate });

  const changeRate = (value: string) => {
    setRate(value);
    if (isValidRate(value)) setAppliedRate(value);
  };

  return (
    <Card title="Taxes" description="How much tax the paid salaries may need.">
      <div className={s.filters}>
        <SelectField label="Year" value={year} onChange={(e) => setYear(Number(e.target.value))}>
          {YEARS.map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </SelectField>
        <TextField
          label="Tax rate, %"
          inputMode="decimal"
          placeholder={report.data?.ratePercent ?? '10'}
          value={rate}
          error={isValidRate(rate) ? undefined : 'From 0 to 100, at most 2 decimals'}
          onChange={(e) => changeRate(e.target.value.trim())}
        />
      </div>
      <QueryState query={report} errorTitle="The tax report is not available">
        {(data) =>
          data.lines.length === 0 ? (
            <p className={s.empty}>No salaries were paid in {data.year}</p>
          ) : (
            <>
              <Table bordered>
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th data-right>Payouts</th>
                    <th data-right>Paid</th>
                    <th data-right>In ZEC</th>
                    <th data-right>Tax at {data.ratePercent}%</th>
                  </tr>
                </thead>
                <tbody>
                  {data.lines.map((line) => (
                    <tr key={`${line.employeeId}-${line.currency}`}>
                      <td>{line.fullName}</td>
                      <td data-right>{line.payoutCount}</td>
                      <td data-right data-mono>
                        {formatFiat(line.fiatAmount, line.currency)}
                      </td>
                      <td data-right data-mono>
                        {formatCoins(line.amount, 4)}
                      </td>
                      <td data-right data-mono>
                        {formatFiat(line.estimatedTax, line.currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
              <div className={s.totals}>
                {data.totals.map((total) => (
                  <span key={total.currency}>
                    Total {formatFiat(total.fiatAmount, total.currency)} · tax{' '}
                    <b>{formatFiat(total.estimatedTax, total.currency)}</b>
                  </span>
                ))}
              </div>
            </>
          )
        }
      </QueryState>
      <Notice tone="info">
        A rough estimate with one flat rate, for planning only. It is not tax advice: deductions,
        brackets and local rules are not counted.
      </Notice>
    </Card>
  );
};
