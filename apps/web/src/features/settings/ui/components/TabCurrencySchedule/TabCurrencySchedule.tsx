// SPDX-License-Identifier: AGPL-3.0-or-later
// Salary currency, the time zone and the payout day.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldErrors } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { CompanySettings, payoutDaySchema } from '../../../domain/settingsTypes';
import { useSaveSettingsForm } from '../../hooks/useSettings';
import { PayoutDaySelect } from '../PayoutDaySelect/PayoutDaySelect';
import { SaveResult } from '../SaveResult/SaveResult';
import { TimezoneSelect } from '../TimezoneSelect/TimezoneSelect';
import s from './TabCurrencySchedule.module.css';

const scheduleSchema = z.object({ timezone: z.string(), payoutDay: payoutDaySchema });
type ScheduleForm = z.infer<typeof scheduleSchema>;

const toForm = ({ timezone, payoutDay }: CompanySettings): ScheduleForm => ({
  timezone,
  payoutDay,
});

export const TabCurrencySchedule: React.FC<{ settings: CompanySettings }> = ({ settings }) => {
  const form = useForm<ScheduleForm>({
    resolver: zodResolver(scheduleSchema),
    defaultValues: toForm(settings),
  });
  const { update, save } = useSaveSettingsForm(form, toForm);
  const { errors, isDirty } = form.formState;
  const serverErrors = getFieldErrors(update.error);

  return (
    <Card title="Currency and schedule" description="When payouts start and how salaries are set.">
      <form onSubmit={form.handleSubmit(save)} className={s.form} noValidate>
        <div className={s.grid}>
          <TextField
            label="Salary currency"
            value={settings.currency}
            disabled
            hint="Fixed after the setup"
          />
          <PayoutDaySelect
            error={errors.payoutDay?.message ?? serverErrors.payout_day}
            {...form.register('payoutDay', { valueAsNumber: true })}
          />
          <TimezoneSelect
            current={settings.timezone}
            error={serverErrors.timezone}
            {...form.register('timezone')}
          />
        </div>
        <SaveResult error={update.error} isSaved={update.isSuccess && !isDirty} />
        <div className={s.footer}>
          <Button type="submit" loading={update.isPending} disabled={!isDirty}>
            Save schedule
          </Button>
        </div>
      </form>
    </Card>
  );
};
