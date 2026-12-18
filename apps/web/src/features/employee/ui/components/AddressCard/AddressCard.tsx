// SPDX-License-Identifier: AGPL-3.0-or-later
// The shielded address for the salary: it is accepted after a test transfer with a code in the memo.
import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getErrorMessage, getFieldError, hasCode } from '../../../../../shared/domain/errors';
import { formatDate } from '../../../../../shared/lib/format';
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
          placeholder="utest1…"
          error={errors.address?.message ?? fieldError}
          {...register('address')}
        />
        <Button type="submit" className={s.submit} loading={add.isPending}>
          Send test transfer
        </Button>
      </form>
      {isReplacing && (
        <Notice tone="warning">
          Payouts pause until the new address is confirmed.
        </Notice>
      )}
      {add.error && !fieldError && <Notice tone="error">{getErrorMessage(add.error)}</Notice>}
    </>
  );
};

const isPast = (iso: string) => new Date(iso).getTime() <= Date.now();

const ConfirmCodeForm: React.FC<{ address: PayoutAddress; onExpire: () => void }> = ({
  address,
  onExpire,
}) => {
  const { confirm } = useAddressActions();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof codeSchema>>({
    resolver: zodResolver(codeSchema),
    defaultValues: { code: '' },
  });

  const codeError = getFieldError(confirm.error, 'code', 'wrong_code');
  // The server no longer waits for a code, so the form is of no use
  const isCodeGone = hasCode(confirm.error, 'no_pending_code');
  useEffect(() => {
    if (isCodeGone) onExpire();
  }, [isCodeGone, onExpire]);

  return (
    <>
      <Notice tone="info">
        Enter the 6-digit code from the test transfer memo. Attempts left: {address.attemptsLeft}.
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
        The code expires in{' '}
        <CountdownTimer expiresAtIso={address.codeExpiresAt} onExpire={onExpire} />
      </span>
      {confirm.error && !codeError && (
        <Notice tone="error">{getErrorMessage(confirm.error)}</Notice>
      )}
    </>
  );
};

// A new test transfer gives a new expiry time, so the key starts this part over
const PendingCode: React.FC<{ address: PayoutAddress }> = ({ address }) => {
  const [isExpired, setIsExpired] = useState(() => isPast(address.codeExpiresAt));

  if (isExpired) {
    return <Notice tone="warning">The code has expired. Send a new test transfer.</Notice>;
  }
  return <ConfirmCodeForm address={address} onExpire={() => setIsExpired(true)} />;
};

export const AddressCard: React.FC<{ address: PayoutAddress | null }> = ({ address }) => {
  const status = address && STATUS[address.status];

  return (
    <Card
      title="Payout address"
      actions={status && <Badge tone={status.tone}>{status.label}</Badge>}
    >
      <div className={s.body}>
        {address && (
          <div className={s.current}>
            <div>
              <span className={s.label}>Current address</span>
              <AddressChip address={address.address} />
            </div>
            {address.verifiedAt && (
              <span className={s.verified}>Confirmed {formatDate(address.verifiedAt)}</span>
            )}
          </div>
        )}
        {address?.status === 'pending' && (
          <PendingCode key={address.codeExpiresAt} address={address} />
        )}
        {address?.status === 'failed' && (
          <Notice tone="error">Too many wrong codes. Send a new test transfer.</Notice>
        )}
        <NewAddressForm isReplacing={address?.status === 'verified'} />
      </div>
    </Card>
  );
};
