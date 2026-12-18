// SPDX-License-Identifier: AGPL-3.0-or-later
// Amount of testnet coins, given in zatoshi.
import React from 'react';
import { Zatoshi, formatCoins } from '../../domain/money';
import s from './TazAmount.module.css';

export const TazAmount: React.FC<{
  amount: Zatoshi;
  decimals?: 2 | 4 | 8;
  size?: 'md' | 'lg';
}> = ({ amount, decimals = 2, size = 'md' }) => (
  <span className={`${s.amount} ${s[size]}`}>
    <span className={s.value}>{formatCoins(amount, decimals)} TAZ</span>
  </span>
);
