// SPDX-License-Identifier: AGPL-3.0-or-later
// QR code for topping up the wallet, with an optional amount and memo.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getErrorMessage, getFieldErrors } from '../../../../../shared/domain/errors';
import { parseCoins } from '../../../../../shared/domain/money';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QrLink } from '../../../../../shared/ui/QrLink/QrLink';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { paymentRequestSchema } from '../../../domain/accountTypes';
import { usePaymentLink, useTopUpAddress } from '../../hooks/useAccount';
import s from './TopUpCard.module.css';

type FormValues = z.infer<typeof paymentRequestSchema>;

export const TopUpCard: React.FC = () => {
  const { data: address } = useTopUpAddress();
  const paymentLink = usePaymentLink();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(paymentRequestSchema),
    defaultValues: { amount: '', memo: '' },
  });

  const serverErrors = getFieldErrors(paymentLink.error);
  const link = paymentLink.data ?? address?.paymentUri;

  return (
    <Card
      title="Top up"
      description="Scan the code with any Zcash testnet wallet. Add an amount to fill it in for the sender."
    >
      <form
        className={s.form}
        noValidate
        onSubmit={handleSubmit(({ amount, memo }) =>
          paymentLink.mutate({ amount: parseCoins(amount), memo }),
        )}
      >
        {link && <QrLink value={link} label="Payment link" />}
        <div className={s.grid}>
          <TextField
            label="Amount, TAZ"
            inputMode="decimal"
            autoComplete="off"
            error={errors.amount?.message ?? serverErrors.amount_zat}
            {...register('amount')}
          />
          <TextField
            label="Memo (optional)"
            autoComplete="off"
            hint="Visible only to the sender and the company"
            error={errors.memo?.message ?? serverErrors.memo}
            {...register('memo')}
          />
        </div>
        {paymentLink.error && !Object.keys(serverErrors).length && (
          <Notice tone="error">{getErrorMessage(paymentLink.error)}</Notice>
        )}
        <div className={s.footer}>
          <Button type="submit" variant="secondary" loading={paymentLink.isPending}>
            Create payment request
          </Button>
        </div>
      </form>
    </Card>
  );
};
