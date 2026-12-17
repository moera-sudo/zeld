// SPDX-License-Identifier: AGPL-3.0-or-later
// Labeled text input with hint, error and an optional right-side slot.
import React, { useId } from 'react';
import s from './TextField.module.css';

export interface TextFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  hint?: string;
  rightSlot?: React.ReactNode;
}

export const TextField = React.forwardRef<HTMLInputElement, TextFieldProps>(
  ({ label, error, hint, rightSlot, id, className = '', ...props }, ref) => {
    const autoId = useId();
    const inputId = id ?? autoId;
    const inputCls = [s.input, rightSlot ? s.withSlot : '', error ? s.invalid : '', className]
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
            className={inputCls}
            aria-invalid={Boolean(error)}
            {...props}
          />
          {rightSlot && <div className={s.slot}>{rightSlot}</div>}
        </div>
        {error ? (
          <span className={s.error}>{error}</span>
        ) : (
          hint && <span className={s.hint}>{hint}</span>
        )}
      </div>
    );
  },
);
TextField.displayName = 'TextField';
