// SPDX-License-Identifier: AGPL-3.0-or-later
// Fiat salary of one employee, its priority and the payout window.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getErrorMessage, getFieldErrors } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Loader } from '../../../../../shared/ui/Loader/Loader';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { CompanySettings, TimezoneSelect, useCompanySettings } from '../../../../settings';
import { MAX_PRIORITY, SalarySetting, salarySettingSchema } from '../../../domain/payrollTypes';
import { useSalarySetting, useSaveSalary } from '../../hooks/usePayroll';
import s from './SalarySettingsModal.module.css';

type FormValues = z.infer<typeof salarySettingSchema>;

const toForm = (saved: SalarySetting | null, company: CompanySettings): FormValues => ({
  amount: saved?.amount ?? '',
  currency: saved?.currency ?? company.currency,
  priority: saved?.priority ?? 1,
  payoutDate: saved?.payoutDate ?? '',
  payoutTime: saved?.payoutTime.slice(0, 5) ?? '',
  timezone: saved?.timezone ?? company.timezone,
});

const SalaryForm: React.FC<{
  employeeId: string;
  initial: FormValues;
  onClose: () => void;
}> = ({ employeeId, initial, onClose }) => {
  const save = useSaveSalary();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(salarySettingSchema), defaultValues: initial });

  const serverErrors = getFieldErrors(save.error);
  // The API checks that the window is in the future as a whole request
  const requestError = serverErrors.body ?? serverErrors.payout_date;

  return (
    <form
      className={s.form}
      noValidate
      onSubmit={handleSubmit((values) =>
        save.mutate({ employeeId, ...values }, { onSuccess: onClose }),
      )}
    >
      <div className={s.row}>
        <TextField
          label="Salary amount"
          inputMode="decimal"
          autoComplete="off"
          autoFocus
          error={errors.amount?.message ?? serverErrors.amount}
          {...register('amount')}
        />
        <SelectField
          label="Currency"
          error={errors.currency?.message ?? serverErrors.currency}
          {...register('currency')}
        >
          <option value="USD">USD</option>
          <option value="KZT">KZT</option>
        </SelectField>
      </div>
      <TextField
        label="Priority"
        type="number"
        min={1}
        max={MAX_PRIORITY}
        hint="1 is paid first when the balance does not cover the whole payroll"
        error={errors.priority?.message ?? serverErrors.priority}
        {...register('priority', { valueAsNumber: true })}
      />
      <div className={s.row}>
        <TextField
          label="Payout date"
          type="date"
          error={errors.payoutDate?.message ?? requestError}
          {...register('payoutDate')}
        />
        <TextField
          label="Payout time"
          type="time"
          error={errors.payoutTime?.message ?? serverErrors.payout_time}
          {...register('payoutTime')}
        />
      </div>
      <TimezoneSelect
        current={initial.timezone}
        error={serverErrors.timezone}
        {...register('timezone')}
      />
      {save.error && !Object.keys(serverErrors).length && (
        <Notice tone="error">{getErrorMessage(save.error)}</Notice>
      )}
      <ModalFooter>
        <Button variant="ghost" onClick={onClose}>
          Cancel
        </Button>
        <Button type="submit" loading={save.isPending}>
          Save salary
        </Button>
      </ModalFooter>
    </form>
  );
};

export const SalarySettingsModal: React.FC<{
  employee: { id: string; name: string };
  onClose: () => void;
}> = ({ employee, onClose }) => {
  const salary = useSalarySetting(employee.id);
  const company = useCompanySettings();

  return (
    <Modal
      open
      onClose={onClose}
      title={`Salary: ${employee.name}`}
      subtitle="The fiat amount is converted to TAZ at the rate of the payout moment."
      size="md"
    >
      <QueryState query={company} errorTitle="Company settings are not loaded" placeholder={<Loader />}>
        {(settings) => (
          <QueryState query={salary} errorTitle="The salary is not loaded" placeholder={<Loader />}>
            {(saved) => (
              <SalaryForm
                employeeId={employee.id}
                initial={toForm(saved, settings)}
                onClose={onClose}
              />
            )}
          </QueryState>
        )}
      </QueryState>
    </Modal>
  );
};
