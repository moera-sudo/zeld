// SPDX-License-Identifier: AGPL-3.0-or-later
// A link to another page that looks like a button, e.g. "Top up" next to a problem.
import React from 'react';
import { Link, LinkProps } from 'react-router-dom';
import s from './Button.module.css';

export const ButtonLink: React.FC<
  LinkProps & { variant?: 'primary' | 'secondary' | 'ghost'; size?: 'md' | 'sm' }
> = ({ variant = 'secondary', size = 'sm', className = '', ...props }) => (
  <Link
    className={[s.button, s[variant], s[size], className].filter(Boolean).join(' ')}
    {...props}
  />
);
