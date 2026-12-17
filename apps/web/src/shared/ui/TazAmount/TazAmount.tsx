// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import { Zatoshi, formatCoins, zatoshiToUsd } from '../../domain/money';
import s from './TazAmount.module.css';

export const TazAmount: React.FC<{
  amount: Zatoshi;
  usdPerZec?: number;
  decimals?: 2 | 4 | 8;
  size?: 'md' | 'lg';
}> = ({ amount, usdPerZec, decimals = 2, size = 'md' }) => (
  <span className={`${s.amount} ${s[size]}`}>
    <span className={s.value}>{formatCoins(amount, decimals)} TAZ</span>
    {usdPerZec !== undefined && (
      <span className={s.fiat}>≈ ${zatoshiToUsd(amount, usdPerZec)}</span>
    )}
  </span>
);
