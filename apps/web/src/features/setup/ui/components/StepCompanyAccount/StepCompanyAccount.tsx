// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 1: company name and administrator account with master password.
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff } from 'lucide-react';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { SetupDraft } from '../../../domain/setupTypes';
import { companyAccountSchema } from '../../../domain/setupValidation';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { PasswordStrength } from '../PasswordStrength/PasswordStrength';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepCompanyAccount.module.css';

type FormValues = z.infer<typeof companyAccountSchema>;

export const StepCompanyAccount: React.FC<{
  draft: SetupDraft;
  onNext: (patch: Partial<SetupDraft>) => void;
}> = ({ draft, onNext }) => {
  const [showPass, setShowPass] = useState(false);

  const {
    register,
    watch,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(companyAccountSchema),
    defaultValues: {
      companyName: draft.companyName,
      adminName: draft.adminName,
      adminLogin: draft.adminLogin,
      password: draft.password,
      confirmPassword: draft.password,
    },
  });

  const submit = (values: FormValues) => {
    onNext({
      companyName: values.companyName,
      adminName: values.adminName,
      adminLogin: values.adminLogin,
      password: values.password,
    });
  };

  const eyeToggle = (
    <button
      type="button"
      className={s.eye}
      onClick={() => setShowPass((v) => !v)}
      aria-label={showPass ? 'Hide password' : 'Show password'}
    >
      {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
    </button>
  );

  return (
    <StepLayout
      step={1}
      total={SETUP_TOTAL_STEPS}
      title="Company and administrator account"
      onSubmit={handleSubmit(submit)}
      primary={{ label: 'Next', type: 'submit' }}
    >
      <TextField
        label="Company name"
        placeholder="Acme Crypto"
        error={errors.companyName?.message}
        {...register('companyName')}
      />

      <div className={s.row}>
        <TextField
          label="Administrator name"
          placeholder="Alikhan"
          error={errors.adminName?.message}
          {...register('adminName')}
        />
        <TextField
          label="Login"
          placeholder="admin"
          autoComplete="username"
          error={errors.adminLogin?.message}
          {...register('adminLogin')}
        />
      </div>

      <div className={s.row}>
        <TextField
          label="Password"
          type={showPass ? 'text' : 'password'}
          placeholder="At least 10 characters"
          autoComplete="new-password"
          error={errors.password?.message}
          rightSlot={eyeToggle}
          {...register('password')}
        />
        <TextField
          label="Repeat password"
          type={showPass ? 'text' : 'password'}
          placeholder="••••••••••"
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          {...register('confirmPassword')}
        />
      </div>

      <PasswordStrength password={watch('password') ?? ''} />
    </StepLayout>
  );
};
