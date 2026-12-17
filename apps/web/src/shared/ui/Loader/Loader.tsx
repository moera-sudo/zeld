// SPDX-License-Identifier: AGPL-3.0-or-later
// Spinner for pages and blocks that are still loading.
import React from 'react';
import { Loader2 } from 'lucide-react';
import s from './Loader.module.css';

export const Loader: React.FC = () => (
  <div className={s.loader} role="status" aria-label="Loading">
    <Loader2 size={28} className={s.spin} />
  </div>
);
