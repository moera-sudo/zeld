// SPDX-License-Identifier: AGPL-3.0-or-later
// Title of a page with its main actions.
import React from 'react';
import s from './PageHeader.module.css';

export const PageHeader: React.FC<{ title: string; actions?: React.ReactNode }> = ({
  title,
  actions,
}) => (
  <header className={s.header}>
    <h1 className={s.title}>{title}</h1>
    {actions && <div className={s.actions}>{actions}</div>}
  </header>
);
