// SPDX-License-Identifier: AGPL-3.0-or-later
// Form of the auth pages with the large submit button and the server error under it.
import React from 'react';
import { Loader2 } from 'lucide-react';
import s from './AuthForm.module.css';

export const AuthForm: React.FC<{
  submitLabel: string;
  isSubmitting: boolean;
  error?: string | null;
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void;
  children?: React.ReactNode;
}> = ({ submitLabel, isSubmitting, error, onSubmit, children }) => (
  <form onSubmit={onSubmit} className={s.form} noValidate>
    {children}
    <button type="submit" className={s.submit} disabled={isSubmitting}>
      {isSubmitting && <Loader2 size={18} className={s.spin} />}
      {submitLabel}
    </button>
    {error && (
      <p className={s.serverError} role="alert">
        {error}
      </p>
    )}
  </form>
);
