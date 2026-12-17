// SPDX-License-Identifier: AGPL-3.0-or-later
// Restores an existing testnet wallet from its seed phrase.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldError, getFieldErrors } from '../../../../../shared/domain/errors';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PasswordPair } from '../../../../../shared/ui/PasswordPair/PasswordPair';
import { TextArea } from '../../../../../shared/ui/TextArea/TextArea';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { importWalletSchema } from '../../../domain/setupRules';
import { WalletImport } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { StepLayout } from '../StepLayout/StepLayout';
import { getWalletPasswordError, WalletFormProps } from './walletForm';

type FormValues = z.infer<typeof importWalletSchema>;

export const ImportWalletForm: React.FC<
  WalletFormProps & { onImport: (wallet: WalletImport) => void }
> = ({ tabs, isSaving, error, onBack, onImport }) => {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(importWalletSchema),
    defaultValues: { seedPhrase: '', birthdayHeight: '', password: '', confirmPassword: '' },
  });

  const serverErrors = getFieldErrors(error);
  const seedError = getFieldError(error, 'seed_phrase', 'invalid_seed');

  const submit = ({ seedPhrase, password, birthdayHeight }: FormValues) => {
    onImport({
      seedPhrase,
      password,
      birthdayHeight: birthdayHeight ? Number(birthdayHeight) : null,
    });
  };

  return (
    <StepLayout
      step={3}
      total={SETUP_TOTAL_STEPS}
      title="Company wallet"
      onBack={onBack}
      backDisabled={isSaving}
      onSubmit={handleSubmit(submit)}
      primary={{ label: 'Import wallet', type: 'submit', loading: isSaving }}
    >
      {tabs}
      <TextArea
        label="Seed phrase, words separated by spaces"
        rows={3}
        monospace
        autoComplete="off"
        autoCapitalize="none"
        spellCheck={false}
        placeholder="word1 word2 ... word24"
        error={errors.seedPhrase?.message ?? seedError}
        {...register('seedPhrase')}
      />
      <TextField
        label="Wallet birthday (optional)"
        placeholder="Block number"
        inputMode="numeric"
        autoComplete="off"
        hint="The first block to scan. Without it the whole chain is scanned, which takes much longer."
        error={errors.birthdayHeight?.message ?? serverErrors.birthday_height}
        {...register('birthdayHeight')}
      />
      <PasswordPair
        label="New wallet password"
        rule="At least 12 characters"
        password={{
          error: errors.password?.message ?? getWalletPasswordError(error),
          ...register('password'),
        }}
        confirm={{ error: errors.confirmPassword?.message, ...register('confirmPassword') }}
      />
      <Notice tone="warning">
        Only testnet wallets are supported. The key is encrypted with the wallet password, which
        must differ from the login password, and is stored only on this server.
      </Notice>
    </StepLayout>
  );
};
