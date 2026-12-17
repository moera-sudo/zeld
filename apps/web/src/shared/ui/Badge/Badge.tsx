// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import s from './Badge.module.css';

export type BadgeTone = 'success' | 'warning' | 'danger' | 'info' | 'neutral';

export const Badge: React.FC<{
  tone?: BadgeTone;
  children: React.ReactNode;
}> = ({ tone = 'neutral', children }) => (
  <span className={`${s.badge} ${s[tone]}`}>{children}</span>
);
