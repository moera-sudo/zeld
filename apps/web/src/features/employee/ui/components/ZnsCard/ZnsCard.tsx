// SPDX-License-Identifier: AGPL-3.0-or-later
// A Zcash name instead of a long address: payouts follow the address the name points to.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { getFieldError } from '../../../../../shared/domain/errors';
import { formatDateTime } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { ZnsBinding, znsNameSchema, ZnsStatus } from '../../../domain/employeeTypes';
import { useZnsActions } from '../../hooks/useEmployee';
import s from '../cardLayout.module.css';

const STATUS: Record<ZnsStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Waiting for the code', tone: 'warning' },
  active: { label: 'Linked', tone: 'success' },
  changed: { label: 'Address changed', tone: 'danger' },
};

// These errors belong next to the name field
const NAME_ERRORS = [
  'invalid_zns_name',
  'zns_name_not_found',
  'invalid_address',
  'wrong_network',
  'address_not_shielded',
];

const LinkForm: React.FC = () => {
  const { link } = useZnsActions();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<z.infer<typeof znsNameSchema>>({
    resolver: zodResolver(znsNameSchema),
    defaultValues: { name: '' },
  });
  const fieldError = getFieldError(link.error, 'name', ...NAME_ERRORS);

  return (
    <>
      <form
        className={s.form}
        noValidate
        onSubmit={handleSubmit(({ name }) => link.mutate(name, { onSuccess: () => reset() }))}
      >
        <TextField
          label="Zcash name"
          placeholder="alice.zcash"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          error={errors.name?.message ?? fieldError}
          {...register('name')}
        />
        <Button type="submit" className={s.submit} loading={link.isPending}>
          Link name
        </Button>
      </form>
      {!fieldError && <ErrorNotice error={link.error} />}
    </>
  );
};

const LinkedName: React.FC<{ binding: ZnsBinding }> = ({ binding }) => {
  const { reverify, unlink } = useZnsActions();

  return (
    <>
      <div className={s.current}>
        <div>
          <span className={s.label}>Your name</span>
          <span className={s.name}>{binding.name}</span>
        </div>
        <span className={s.verified}>Checked {formatDateTime(binding.checkedAt)}</span>
      </div>
      {binding.problem && <ProblemNote problem={binding.problem} />}
      {binding.status === 'pending' && (
        <Notice tone="info">The code form is in the payout address card above.</Notice>
      )}
      <div className={s.actions}>
        {binding.status === 'changed' && (
          <Button loading={reverify.isPending} onClick={() => reverify.mutate()}>
            Confirm new address
          </Button>
        )}
        <Button variant="secondary" loading={unlink.isPending} onClick={() => unlink.mutate()}>
          Remove name
        </Button>
      </div>
      <ErrorNotice error={reverify.error ?? unlink.error} />
    </>
  );
};

export const ZnsCard: React.FC<{ binding: ZnsBinding | null }> = ({ binding }) => {
  const status = binding && STATUS[binding.status];

  return (
    <Card
      title="Zcash name"
      description={
        binding
          ? undefined
          : 'Link a name instead of a long address: payouts follow the address it points to.'
      }
      actions={status && <Badge tone={status.tone}>{status.label}</Badge>}
    >
      <div className={s.body}>{binding ? <LinkedName binding={binding} /> : <LinkForm />}</div>
    </Card>
  );
};
