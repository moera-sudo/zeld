// SPDX-License-Identifier: AGPL-3.0-or-later
// Password of a new wallet, the server answers with the seed phrase.
import React from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { PasswordPair } from '../../../../../shared/ui/PasswordPair/PasswordPair';
import { createWalletSchema } from '../../../domain/setupRules';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { PasswordStrength } from '../PasswordStrength/PasswordStrength';
import { StepLayout } from '../StepLayout/StepLayout';
import { getWalletPasswordError, WalletFormProps } from './walletForm';
import s from './StepWallet.module.css';

type FormValues = z.infer<typeof createWalletSchema>;

export const CreateWalletForm: React.FC<
  WalletFormProps & { onCreate: (password: string) => void }
> = ({ tabs, isSaving, error, onBack, onCreate }) => {
  const {
    register,
    control,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(createWalletSchema),
    defaultValues: { password: '', confirmPassword: '' },
  });

  const password = useWatch({ control, name: 'password' });

  return (
    <StepLayout
      step={3}
      total={SETUP_TOTAL_STEPS}
      title="Company wallet"
      onBack={onBack}
      backDisabled={isSaving}
      onSubmit={handleSubmit(({ password }) => onCreate(password))}
      primary={{ label: 'Generate 24 words', type: 'submit', loading: isSaving }}
    >
      {tabs}
      <PasswordPair
        label="Wallet password"
        rule="At least 12 characters"
        password={{
          error: errors.password?.message ?? getWalletPasswordError(error),
          ...register('password'),
        }}
        confirm={{ error: errors.confirmPassword?.message, ...register('confirmPassword') }}
      />
      <PasswordStrength password={password} />
      <div className={s.generate}>
        <p className={s.generateText}>
          The server will generate a 24-word seed phrase and immediately encrypt the spending key
          with the wallet password. It must differ from the login password and is needed after every
          restart of the server.
        </p>
      </div>
    </StepLayout>
  );
};
