// SPDX-License-Identifier: AGPL-3.0-or-later
// Starts a new payroll period as a draft.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Plus } from 'lucide-react';
import { getErrorMessage, getFieldErrors, isFieldError } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { NewPeriod, newPeriodSchema } from '../../../domain/payrollTypes';
import { usePeriodActions } from '../../hooks/usePayroll';
import s from './NewPeriodForm.module.css';

export const NewPeriodForm: React.FC = () => {
  const { create } = usePeriodActions();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<NewPeriod>({
    resolver: zodResolver(newPeriodSchema),
    defaultValues: { start: '', end: '' },
  });

  const serverErrors = getFieldErrors(create.error);

  return (
    <Card title="New period" description="Every active employee with a salary is included.">
      <form
        className={s.form}
        noValidate
        onSubmit={handleSubmit((period) => create.mutate(period, { onSuccess: () => reset() }))}
      >
        <TextField
          label="First day"
          type="date"
          error={errors.start?.message ?? serverErrors.period_start}
          {...register('start')}
        />
        <TextField
          label="Last day"
          type="date"
          error={errors.end?.message ?? serverErrors.period_end ?? serverErrors.body}
          {...register('end')}
        />
        <Button type="submit" className={s.submit} loading={create.isPending}>
          {!create.isPending && <Plus size={16} />}
          Create draft
        </Button>
      </form>
      {create.error && !isFieldError(create.error, []) && (
        <Notice tone="error">{getErrorMessage(create.error)}</Notice>
      )}
    </Card>
  );
};
