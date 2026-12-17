// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 1: the company and the login of the accountant.
import React from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldError, getFieldErrors } from '../../../../../shared/domain/errors';
import { PasswordPair } from '../../../../../shared/ui/PasswordPair/PasswordPair';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { getBrowserTimezone, TimezoneSelect } from '../../../../settings';
import { companySchema } from '../../../domain/setupRules';
import { NewCompany } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { PasswordStrength } from '../PasswordStrength/PasswordStrength';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepCompanyAccount.module.css';

type FormValues = z.infer<typeof companySchema>;

const browserTimezone = getBrowserTimezone();

export const StepCompanyAccount: React.FC<{
  isSaving: boolean;
  error: unknown;
  onSubmit: (company: NewCompany) => void;
}> = ({ isSaving, error, onSubmit }) => {
  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(companySchema),
    defaultValues: {
      setupCode: '',
      companyName: '',
      currency: 'USD',
      timezone: browserTimezone,
      login: '',
      password: '',
      confirmPassword: '',
    },
  });

  const password = useWatch({ control, name: 'password' });
  const serverErrors = getFieldErrors(error);
  const codeError = getFieldError(error, 'setup_code', 'wrong_setup_code');
  const loginError = getFieldError(error, 'login', 'login_taken');

  return (
    <StepLayout
      step={1}
      total={SETUP_TOTAL_STEPS}
      title="Company and accountant account"
      onSubmit={handleSubmit(onSubmit)}
      primary={{ label: 'Create company', type: 'submit', loading: isSaving }}
    >
      <TextField
        label="Setup code"
        placeholder="XXXX-XXXX-XXXX-XXXX"
        autoComplete="off"
        autoCapitalize="characters"
        spellCheck={false}
        hint="Printed in the server console. To get a new one, run make setup-code on the server."
        error={errors.setupCode?.message ?? codeError}
        {...register('setupCode')}
      />

      <div className={s.row}>
        <TextField
          label="Company name"
          placeholder="Company name"
          autoComplete="organization"
          error={errors.companyName?.message ?? serverErrors.company_name}
          {...register('companyName')}
        />
        <TextField
          label="Accountant login"
          placeholder="Latin letters, digits and . _ @ + -"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          error={errors.login?.message ?? loginError}
          {...register('login')}
        />
      </div>

      <div className={s.row}>
        <SelectField
          label="Salary currency"
          hint="Cannot be changed later"
          error={errors.currency?.message ?? serverErrors.currency}
          {...register('currency')}
        >
          <option value="USD">USD (US dollar)</option>
          <option value="KZT">KZT (Kazakhstani tenge)</option>
        </SelectField>
        <TimezoneSelect
          current={browserTimezone}
          error={errors.timezone?.message ?? serverErrors.timezone}
          {...register('timezone')}
        />
      </div>

      <PasswordPair
        label="Login password"
        rule="At least 10 characters"
        password={{
          error: errors.password?.message ?? serverErrors.password,
          ...register('password'),
        }}
        confirm={{ error: errors.confirmPassword?.message, ...register('confirmPassword') }}
      />

      <PasswordStrength password={password} />
    </StepLayout>
  );
};
