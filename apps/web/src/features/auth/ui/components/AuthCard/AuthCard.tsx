// SPDX-License-Identifier: AGPL-3.0-or-later
// Frame of the sign-in and invitation pages: the visual on the left, the form on the right.
import React from 'react';
import { AuthVisual } from '../AuthVisual/AuthVisual';
import s from './AuthCard.module.css';

const HEADLINE = 'Private payroll in Zcash — simple and secure.';

export const AuthCard: React.FC<{
  title: string;
  subtitle?: React.ReactNode;
  children?: React.ReactNode;
}> = ({ title, subtitle, children }) => (
  <div className={s.card}>
    <AuthVisual headline={HEADLINE} />
    <div className={s.formSide}>
      <div className={s.formInner}>
        <h1 className={s.title}>{title}</h1>
        {subtitle && <p className={s.subtitle}>{subtitle}</p>}
        <hr className={s.divider} />
        {children}
      </div>
    </div>
  </div>
);
