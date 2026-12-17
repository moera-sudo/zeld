// SPDX-License-Identifier: AGPL-3.0-or-later
// Pill button with primary, secondary and ghost variants and a loading state.
import React from 'react';
import { Loader2 } from 'lucide-react';
import s from './Button.module.css';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'md' | 'sm';
  loading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  className = '',
  type = 'button',
  children,
  ...props
}) => (
  <button
    type={type}
    disabled={disabled || loading}
    className={[s.button, s[variant], s[size], className].filter(Boolean).join(' ')}
    {...props}
  >
    {loading && <Loader2 size={size === 'sm' ? 14 : 18} className={s.spin} />}
    {children}
  </button>
);
