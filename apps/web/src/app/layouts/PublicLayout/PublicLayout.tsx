// SPDX-License-Identifier: AGPL-3.0-or-later
// Public layout: seamless full-screen canvas without a header for login and setup.
import React from 'react';
import { Outlet } from 'react-router-dom';
import s from './PublicLayout.module.css';

export const PublicLayout: React.FC = () => (
  <div className={s.root}>
    <main className={s.main}>
      <Outlet />
    </main>
  </div>
);
