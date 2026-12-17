// SPDX-License-Identifier: AGPL-3.0-or-later
// The shielded address for the salary: it is accepted after a test transfer with a code in the memo.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getErrorMessage, getFieldError } from '../../../../../shared/domain/errors';
import { AddressChip } from '../../../../../shared/ui/AddressChip/AddressChip';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { CountdownTimer } from '../../../../../shared/ui/CountdownTimer/CountdownTimer';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import {
  addressSchema,
  AddressStatus,
  codeSchema,
  PayoutAddress,
} from '../../../domain/employeeTypes';
import { useAddressActions } from '../../hooks/useEmployee';
import s from './AddressCard.module.css';

const STATUS: Record<AddressStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Waiting for the code', tone: 'warning' },
  verified: { label: 'Confirmed', tone: 'success' },
  failed: { label: 'Not confirmed', tone: 'danger' },
  replaced: { label: 'Replaced', tone: 'neutral' },
};

// These errors belong next to the address field
const ADDRESS_ERRORS = ['invalid_address', 'wrong_network', 'address_not_shielded'];

const NewAddressForm: React.FC<{ isReplacing: boolean }> = ({ isReplacing }) => {
  const { add } = useAddressActions();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<z.infer<typeof addressSchema>>({
    resolver: zodResolver(addressSchema),
    defaultValues: { address: '' },
  });

  const fieldError = getFieldError(add.error, 'address', ...ADDRESS_ERRORS);

  return (
    <>
      <form
        className={s.form}
        noValidate
        onSubmit={handleSubmit(({ address }) => add.mutate(address, { onSuccess: () => reset() }))}
      >
        <TextField
          label={isReplacing ? 'New Unified Address' : 'Unified Address'}
          autoComplete="off"
          spellCheck={false}
          hint="Only a shielded testnet address with an Orchard receiver (utest1…)"
          error={errors.address?.message ?? fieldError}
          {...register('address')}
        />
        <Button type="submit" className={s.submit} loading={add.isPending}>
          Send test transfer
        </Button>
      </form>
      {isReplacing && (
        <Notice tone="warning">
          Payouts stop until the new address is confirmed with the code from the test transfer.
        </Notice>
      )}
      {add.error && !fieldError && <Notice tone="error">{getErrorMessage(add.error)}</Notice>}
    </>
  );
};

const ConfirmCodeForm: React.FC<{ address: PayoutAddress }> = ({ address }) => {
  const { confirm } = useAddressActions();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof codeSchema>>({
    resolver: zodResolver(codeSchema),
    defaultValues: { code: '' },
  });

  const codeError = getFieldError(confirm.error, 'code', 'wrong_code', 'no_pending_code');

  return (
    <>
      <Notice tone="info" title="Check your wallet">
        A small test transfer with a 6-digit code in the memo is on its way. Enter the code to
        confirm that the address is yours. Attempts left: {address.attemptsLeft}.
      </Notice>
      <form
        className={s.form}
        noValidate
        onSubmit={handleSubmit(({ code }) => confirm.mutate(code))}
      >
        <TextField
          label="Code from the memo"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          error={errors.code?.message ?? codeError}
          {...register('code')}
        />
        <Button type="submit" className={s.submit} loading={confirm.isPending}>
          Confirm
        </Button>
      </form>
      <span className={s.expires}>
        The code expires in <CountdownTimer expiresAtIso={address.codeExpiresAt} />
      </span>
      {confirm.error && !codeError && (
        <Notice tone="error">{getErrorMessage(confirm.error)}</Notice>
      )}
    </>
  );
};

export const AddressCard: React.FC<{ address: PayoutAddress | null }> = ({ address }) => {
  const status = address && STATUS[address.status];

  return (
    <Card
      title="Payout address"
      description="Salary is sent only to a confirmed shielded address."
      actions={status && <Badge tone={status.tone}>{status.label}</Badge>}
    >
      <div className={s.body}>
        {address && (
          <div className={s.current}>
            <div>
              <span className={s.label}>Current address</span>
              <AddressChip address={address.address} />
            </div>
          </div>
        )}
        {address?.status === 'pending' && <ConfirmCodeForm address={address} />}
        {address?.status === 'failed' && (
          <Notice tone="error">Too many wrong codes. Add the address again to get a new code.</Notice>
        )}
        <NewAddressForm isReplacing={address?.status === 'verified'} />
      </div>
    </Card>
  );
};
