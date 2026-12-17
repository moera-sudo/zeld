// SPDX-License-Identifier: AGPL-3.0-or-later
// Labeled multi-line text input styled like the shared text field.
import React, { useId } from 'react';
import s from './TextArea.module.css';

export interface TextAreaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  error?: string;
  monospace?: boolean;
}

export const TextArea = React.forwardRef<HTMLTextAreaElement, TextAreaProps>(
  ({ label, error, monospace = false, id, ...props }, ref) => {
    const autoId = useId();
    const areaId = id ?? autoId;
    const cls = [s.area, monospace ? s.mono : '', error ? s.invalid : ''].filter(Boolean).join(' ');

    return (
      <div className={s.field}>
        <label htmlFor={areaId} className={s.label}>
          {label}
        </label>
        <textarea ref={ref} id={areaId} className={cls} aria-invalid={Boolean(error)} {...props} />
        {error && <span className={s.error}>{error}</span>}
      </div>
    );
  },
);
TextArea.displayName = 'TextArea';
