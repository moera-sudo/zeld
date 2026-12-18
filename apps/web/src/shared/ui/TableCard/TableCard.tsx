// SPDX-License-Identifier: AGPL-3.0-or-later
// A table on a card, or a short line when there are no rows yet.
import React from 'react';
import { Card } from '../Card/Card';
import { Table } from '../Table/Table';
import s from './TableCard.module.css';

export const TableCard: React.FC<{
  title?: React.ReactNode;
  actions?: React.ReactNode;
  isEmpty?: boolean;
  empty?: string;
  children: React.ReactNode;
}> = ({ title, actions, isEmpty = false, empty, children }) => (
  <Card flush title={title} actions={actions} className={title ? s.titled : undefined}>
    {isEmpty ? <p className={s.empty}>{empty}</p> : <Table>{children}</Table>}
  </Card>
);
