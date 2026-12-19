// SPDX-License-Identifier: AGPL-3.0-or-later
// Frame of the public pages: sign-in and invitation have the visual on the left, plain ones do not.
import React from 'react';
import { AuthVisual } from '../AuthVisual/AuthVisual';
import s from './AuthCard.module.css';

const HEADLINE = 'Private payroll in Zcash — simple and secure.';

export const AuthCard: React.FC<{
  title: string;
  subtitle?: React.ReactNode;
  // Only the form, e.g. for a bank that just checks a file
  plain?: boolean;
  children?: React.ReactNode;
}> = ({ title, subtitle, plain = false, children }) => (
  <div className={plain ? `${s.card} ${s.plain}` : s.card}>
    {!plain && <AuthVisual headline={HEADLINE} />}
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
