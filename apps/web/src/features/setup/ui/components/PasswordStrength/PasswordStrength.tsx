// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import { getPasswordStrength } from '../../../domain/setupValidation';
import s from './PasswordStrength.module.css';

const TONES = ['weak', 'weak', 'fair', 'strong', 'strong'] as const;

export const PasswordStrength: React.FC<{ password: string }> = ({ password }) => {
  if (!password) return null;
  const { score, label } = getPasswordStrength(password);
  const tone = TONES[score];

  return (
    <div className={`${s.strength} ${s[tone]}`} aria-live="polite">
      <div className={s.track}>
        <span className={s.fill} style={{ width: `${Math.max(score, 1) * 25}%` }} />
      </div>
      <span className={s.label}>
        {label} password (it also encrypts the spending key)
      </span>
    </div>
  );
};
