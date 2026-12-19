// SPDX-License-Identifier: AGPL-3.0-or-later
// How far the payouts of a period got, e.g. "3 of 5 confirmed, 2 waiting".
import React from 'react';
import { PeriodProgress as Progress } from '../../../domain/payrollTypes';
import s from './PeriodProgress.module.css';

export const PeriodProgress: React.FC<{ progress: Progress }> = ({ progress }) => {
  if (progress.total === 0) return null;
  const parts = [
    `${progress.confirmed} of ${progress.total} confirmed`,
    progress.inProgress > 0 && `${progress.inProgress} on the way`,
    progress.waiting > 0 && `${progress.waiting} waiting`,
    progress.failed > 0 && `${progress.failed} failed`,
    progress.cancelled > 0 && `${progress.cancelled} cancelled`,
  ].filter(Boolean);

  return (
    <div className={s.progress}>
      <div className={s.bar}>
        <span
          className={s.fill}
          style={{ width: `${(progress.confirmed / progress.total) * 100}%` }}
        />
      </div>
      <span className={s.text}>{parts.join(', ')}</span>
    </div>
  );
};
