// SPDX-License-Identifier: AGPL-3.0-or-later
// Labeled text input for auth forms, compatible with react-hook-form register().
import React from 'react';
import s from './AuthField.module.css';

interface AuthFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  rightSlot?: React.ReactNode;
}

export const AuthField = React.forwardRef<HTMLInputElement, AuthFieldProps>(
  ({ label, error, rightSlot, id, name, ...props }, ref) => {
    const inputId = id ?? `auth-${name}`;
    const inputCls = [s.input, rightSlot ? s.withSlot : '', error ? s.invalid : '']
      .filter(Boolean)
      .join(' ');

    return (
      <div className={s.field}>
        <label htmlFor={inputId} className={s.label}>
          {label}
        </label>
        <div className={s.wrap}>
          <input
            ref={ref}
            id={inputId}
            name={name}
            className={inputCls}
            aria-invalid={Boolean(error)}
            {...props}
          />
          {rightSlot && <div className={s.slot}>{rightSlot}</div>}
        </div>
        {error && <span className={s.error}>{error}</span>}
      </div>
    );
  },
);
AuthField.displayName = 'AuthField';
