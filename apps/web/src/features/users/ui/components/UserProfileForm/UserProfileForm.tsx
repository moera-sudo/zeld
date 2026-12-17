// SPDX-License-Identifier: AGPL-3.0-or-later
// Name, nickname and job title of an employee, for both adding and editing.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { getErrorMessage, getFieldErrors } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { UserProfile, userProfileSchema } from '../../../domain/userTypes';
import s from './UserProfileForm.module.css';

export const UserProfileForm: React.FC<{
  initial?: UserProfile;
  submitLabel: string;
  isSaving: boolean;
  error: unknown;
  // Shown above the buttons, e.g. what happens next
  notice?: React.ReactNode;
  onSubmit: (profile: UserProfile) => void;
  onCancel: () => void;
}> = ({ initial, submitLabel, isSaving, error, notice, onSubmit, onCancel }) => {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(userProfileSchema),
    defaultValues: {
      name: initial?.name ?? '',
      nickname: initial?.nickname ?? '',
      jobTitle: initial?.jobTitle ?? '',
    },
  });

  const serverErrors = getFieldErrors(error);
  const hasFieldErrors = Object.keys(serverErrors).length > 0;

  return (
    <form onSubmit={handleSubmit(onSubmit)} className={s.form} noValidate>
      <TextField
        label="Full name"
        autoFocus
        autoComplete="off"
        error={errors.name?.message ?? serverErrors.full_name}
        {...register('name')}
      />
      <div className={s.row}>
        <TextField
          label="Nickname (optional)"
          autoComplete="off"
          error={errors.nickname?.message ?? serverErrors.nickname}
          {...register('nickname')}
        />
        <TextField
          label="Job title (optional)"
          autoComplete="off"
          error={errors.jobTitle?.message ?? serverErrors.job_title}
          {...register('jobTitle')}
        />
      </div>
      {notice}
      {Boolean(error) && !hasFieldErrors && <Notice tone="error">{getErrorMessage(error)}</Notice>}
      <ModalFooter>
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" loading={isSaving}>
          {submitLabel}
        </Button>
      </ModalFooter>
    </form>
  );
};
