// SPDX-License-Identifier: AGPL-3.0-or-later
// Company name, the public address and the login of the accountant.
import React from 'react';
import { Controller, useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldErrors } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { useAuthStore } from '../../../../auth';
import {
  CompanySettings,
  companyNameSchema,
  publicUrlSchema,
} from '../../../domain/settingsTypes';
import { useSaveSettingsForm } from '../../hooks/useSettings';
import { PublicAddressField } from '../PublicAddressField/PublicAddressField';
import { SaveResult } from '../SaveResult/SaveResult';
import s from './TabCompanyAccount.module.css';

const companySchema = z.object({ companyName: companyNameSchema, publicUrl: publicUrlSchema });
type CompanyForm = z.infer<typeof companySchema>;

const toForm = (settings: CompanySettings): CompanyForm => ({
  companyName: settings.companyName,
  publicUrl: settings.publicUrl ?? '',
});

export const TabCompanyAccount: React.FC<{ settings: CompanySettings }> = ({ settings }) => {
  const login = useAuthStore((state) => state.user?.login);
  const form = useForm<CompanyForm>({
    resolver: zodResolver(companySchema),
    defaultValues: toForm(settings),
  });
  const { update, save } = useSaveSettingsForm(form, toForm);
  const { errors, isDirty } = form.formState;
  const serverErrors = getFieldErrors(update.error);

  return (
    <Card title="Company and accountant profile">
      <form onSubmit={form.handleSubmit(save)} className={s.form} noValidate>
        <div className={s.grid}>
          <TextField
            label="Company name"
            error={errors.companyName?.message ?? serverErrors.company_name}
            {...form.register('companyName')}
          />
          <TextField label="Login" value={login ?? ''} disabled hint="The login cannot be changed" />
        </div>
        <Controller
          name="publicUrl"
          control={form.control}
          render={({ field }) => (
            <PublicAddressField
              value={field.value}
              onChange={field.onChange}
              error={errors.publicUrl?.message ?? serverErrors.public_url}
            />
          )}
        />
        <SaveResult error={update.error} isSaved={update.isSuccess && !isDirty} />
        <div className={s.footer}>
          <Button type="submit" loading={update.isPending} disabled={!isDirty}>
            Save changes
          </Button>
        </div>
      </form>
    </Card>
  );
};
