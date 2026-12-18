// SPDX-License-Identifier: AGPL-3.0-or-later
// A new password and its repetition side by side.
import React from 'react';
import { TextFieldProps } from '../TextField/TextField';
import { PasswordField } from '../PasswordField/PasswordField';
import s from './PasswordPair.module.css';

type FieldProps = Omit<TextFieldProps, 'type' | 'rightSlot' | 'label'> & {
  ref?: React.Ref<HTMLInputElement>;
};

export const PasswordPair: React.FC<{
  label: string;
  // e.g. "At least 10 characters"
  rule: string;
  password: FieldProps;
  confirm: FieldProps;
}> = ({ label, rule, password, confirm }) => (
  <div className={s.row}>
    <PasswordField label={label} placeholder={rule} autoComplete="new-password" {...password} />
    <PasswordField
      label="Repeat password"
      placeholder="••••••••••••"
      autoComplete="new-password"
      {...confirm}
    />
  </div>
);
