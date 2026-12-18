// SPDX-License-Identifier: AGPL-3.0-or-later
// One state in the top bar: a green icon when all is fine, red text when something needs attention.
import React from 'react';
import { Link } from 'react-router-dom';
import { LucideIcon } from 'lucide-react';
import s from './StatusIndicator.module.css';

export const StatusIndicator: React.FC<{
  to: string;
  icon: LucideIcon;
  text: string;
  ok: boolean;
}> = ({ to, icon: Icon, text, ok }) => (
  <Link to={to} className={`${s.indicator} ${ok ? s.active : s.problem}`}>
    <Icon size={18} />
    {text}
  </Link>
);
