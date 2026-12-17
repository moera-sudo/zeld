// SPDX-License-Identifier: AGPL-3.0-or-later
// Payroll periods: a draft is calculated, approved with the password and then sent.
import React from 'react';
import { Card } from '../../../../../shared/ui/Card/Card';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { NewPeriodForm } from '../../components/NewPeriodForm/NewPeriodForm';
import { PeriodCard } from '../../components/PeriodCard/PeriodCard';
import { usePayrollPeriods } from '../../hooks/usePayroll';
import s from './AdminApprovalsPage.module.css';

export const AdminApprovalsPage: React.FC = () => {
  const periods = usePayrollPeriods();

  return (
    <>
      <PageHeader
        title="Payroll"
        description="Review the calculation, approve it with your password and send the payouts"
      />
      <NewPeriodForm />
      <QueryState query={periods} errorTitle="Payroll periods are not loaded">
        {(list) =>
          list.length === 0 ? (
            <Card>
              <p className={s.empty}>No payroll periods yet. Create the first draft above.</p>
            </Card>
          ) : (
            list.map((period) => <PeriodCard key={period.id} period={period} />)
          )
        }
      </QueryState>
    </>
  );
};
