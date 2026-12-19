// SPDX-License-Identifier: AGPL-3.0-or-later
// A new bonus as a draft: who gets it, how much and why.
import React from 'react';
import { Controller, useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldErrors } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { EmployeeSelect } from '../../../../users';
import { newBonusSchema } from '../../../domain/bonusTypes';
import { useBonusActions } from '../../hooks/useBonuses';
import { FormRow, FormStack } from '../../../../../shared/ui/FormLayout/FormLayout';

type FormValues = z.infer<typeof newBonusSchema>;

export const NewBonusModal: React.FC<{ onClose: () => void }> = ({ onClose }) => {
  const { create } = useBonusActions();
  const {
    control,
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(newBonusSchema),
    defaultValues: { employeeId: '', amount: '', currency: 'USD', reason: '' },
  });
  const serverErrors = getFieldErrors(create.error);

  return (
    <Modal open onClose={onClose} title="New bonus" size="md">
      <FormStack onSubmit={handleSubmit((bonus) => create.mutate(bonus, { onSuccess: onClose }))}>
        <Controller
          control={control}
          name="employeeId"
          render={({ field }) => (
            <EmployeeSelect
              value={field.value}
              onChange={field.onChange}
              emptyLabel="Choose the employee"
              hideDismissed
              error={errors.employeeId?.message ?? serverErrors.employee_id}
            />
          )}
        />
        <FormRow>
          <TextField
            label="Amount"
            inputMode="decimal"
            autoComplete="off"
            error={errors.amount?.message ?? serverErrors.amount}
            {...register('amount')}
          />
          <SelectField label="Currency" {...register('currency')}>
            <option value="USD">USD</option>
            <option value="KZT">KZT</option>
          </SelectField>
        </FormRow>
        <TextField
          label="Reason"
          placeholder="For example, project finished early"
          error={errors.reason?.message ?? serverErrors.reason}
          {...register('reason')}
        />
        <ErrorNotice error={create.error} />
        <ModalFooter>
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={create.isPending}>
            Create bonus
          </Button>
        </ModalFooter>
      </FormStack>
    </Modal>
  );
};
