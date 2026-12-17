// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import s from './Table.module.css';

export const Table: React.FC<{
  bordered?: boolean;
  children: React.ReactNode;
}> = ({ bordered = false, children }) => (
  <div className={`${s.wrap} ${bordered ? s.bordered : ''}`}>
    <table className={s.table}>{children}</table>
  </div>
);
