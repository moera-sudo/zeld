// SPDX-License-Identifier: AGPL-3.0-or-later
// Seamless full-screen canvas without a header.
import React from 'react';
import { Outlet } from 'react-router-dom';
import s from './PublicLayout.module.css';

export const PublicCanvas: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className={s.root}>
    <main className={s.main}>{children}</main>
  </div>
);

export const PublicLayout: React.FC = () => (
  <PublicCanvas>
    <Outlet />
  </PublicCanvas>
);
