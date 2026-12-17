// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 4: the public address and the payout day.
import React from 'react';
import { Controller, useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldError, getFieldErrors } from '../../../../../shared/domain/errors';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import {
  payoutDaySchema,
  PayoutDaySelect,
  PublicAddressField,
  publicUrlSchema,
} from '../../../../settings';
import { PayoutSettings } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { StepLayout } from '../StepLayout/StepLayout';

const payoutsSchema = z.object({ publicUrl: publicUrlSchema, payoutDay: payoutDaySchema });

const DEFAULT_PAYOUT_DAY = 25;

export const StepPayouts: React.FC<{
  isSaving: boolean;
  error: unknown;
  onSubmit: (settings: PayoutSettings) => void;
}> = ({ isSaving, error, onSubmit }) => {
  const {
    control,
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<PayoutSettings>({
    resolver: zodResolver(payoutsSchema),
    defaultValues: { publicUrl: window.location.origin, payoutDay: DEFAULT_PAYOUT_DAY },
  });

  const serverErrors = getFieldErrors(error);
  const urlError = getFieldError(error, 'public_url', 'insecure_url');

  return (
    <StepLayout
      step={4}
      total={SETUP_TOTAL_STEPS}
      title="Address and payout day"
      onSubmit={handleSubmit(onSubmit)}
      primary={{ label: 'Finish setup', type: 'submit', loading: isSaving }}
    >
      <Controller
        name="publicUrl"
        control={control}
        render={({ field }) => (
          <PublicAddressField
            value={field.value}
            onChange={field.onChange}
            error={errors.publicUrl?.message ?? urlError}
          />
        )}
      />
      <PayoutDaySelect
        error={errors.payoutDay?.message ?? serverErrors.payout_day}
        {...register('payoutDay', { valueAsNumber: true })}
      />
      <Notice tone="info">Both can be changed later in the company settings.</Notice>
    </StepLayout>
  );
};
