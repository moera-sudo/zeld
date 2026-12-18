// SPDX-License-Identifier: AGPL-3.0-or-later
// Layout of a modal form: fields one under another, and a row of two fields side by side.
import React from 'react';
import s from './FormLayout.module.css';

// The form shows its own errors, so the browser checks are off
export const FormStack: React.FC<React.FormHTMLAttributes<HTMLFormElement>> = (props) => (
  <form className={s.stack} noValidate {...props} />
);

export const FormRow: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className={s.row}>{children}</div>
);
