// SPDX-License-Identifier: AGPL-3.0-or-later
// Card in the middle of the page with one message and an action.
import React from 'react';
import s from './MessageCard.module.css';

export const MessageCard: React.FC<{ title: string; children: React.ReactNode }> = ({
  title,
  children,
}) => (
  <div className={s.card}>
    <h1 className={s.title}>{title}</h1>
    {children}
  </div>
);
