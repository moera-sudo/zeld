// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import s from './PageHeader.module.css';

export const PageHeader: React.FC<{
  title: string;
  description?: string;
  actions?: React.ReactNode;
}> = ({ title, description, actions }) => (
  <header className={s.header}>
    <div className={s.heading}>
      <h1 className={s.title}>{title}</h1>
      {description && <p className={s.description}>{description}</p>}
    </div>
    {actions && <div className={s.actions}>{actions}</div>}
  </header>
);
