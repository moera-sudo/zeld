// SPDX-License-Identifier: AGPL-3.0-or-later
// Soft notice tile with an icon for info, success, warning and error messages.
import React from 'react';
import { AlertCircle, CheckCircle2, Info, TriangleAlert } from 'lucide-react';
import s from './Notice.module.css';

type Tone = 'info' | 'success' | 'warning' | 'error';

const ICONS: Record<Tone, React.ReactNode> = {
  info: <Info size={18} />,
  success: <CheckCircle2 size={18} />,
  warning: <TriangleAlert size={18} />,
  error: <AlertCircle size={18} />,
};

export const Notice: React.FC<{
  tone?: Tone;
  title?: string;
  children?: React.ReactNode;
}> = ({ tone = 'info', title, children }) => (
  <div className={`${s.notice} ${s[tone]}`} role={tone === 'error' ? 'alert' : 'status'}>
    <span className={s.icon}>{ICONS[tone]}</span>
    <div className={s.body}>
      {title && <div className={s.title}>{title}</div>}
      {children && <div className={s.text}>{children}</div>}
    </div>
  </div>
);
