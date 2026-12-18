// SPDX-License-Identifier: AGPL-3.0-or-later
// One state in the top bar: a green icon when all is fine, yellow while waiting, red when someone has to act.
import React from 'react';
import { Link } from 'react-router-dom';
import { LucideIcon } from 'lucide-react';
import s from './StatusIndicator.module.css';

export type StatusTone = 'ok' | 'warning' | 'problem';

export const StatusIndicator: React.FC<{
  to: string;
  icon: LucideIcon;
  text: string;
  tone: StatusTone;
  // The full explanation on hover
  details?: string;
}> = ({ to, icon: Icon, text, tone, details }) => (
  <Link to={to} className={`${s.indicator} ${s[tone]}`} title={details}>
    <Icon size={18} />
    <span className={s.text}>{text}</span>
  </Link>
);
