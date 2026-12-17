// SPDX-License-Identifier: AGPL-3.0-or-later
// Labeled native select styled like the shared text field.
import React, { useId } from 'react';
import { ChevronDown } from 'lucide-react';
import s from './SelectField.module.css';

export interface SelectFieldProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  error?: string;
}

export const SelectField = React.forwardRef<HTMLSelectElement, SelectFieldProps>(
  ({ label, error, id, children, ...props }, ref) => {
    const autoId = useId();
    const selectId = id ?? autoId;

    return (
      <div className={s.field}>
        <label htmlFor={selectId} className={s.label}>
          {label}
        </label>
        <div className={s.wrap}>
          <select
            ref={ref}
            id={selectId}
            className={`${s.select} ${error ? s.invalid : ''}`}
            aria-invalid={Boolean(error)}
            {...props}
          >
            {children}
          </select>
          <ChevronDown size={18} className={s.chevron} aria-hidden="true" />
        </div>
        {error && <span className={s.error}>{error}</span>}
      </div>
    );
  },
);
SelectField.displayName = 'SelectField';
