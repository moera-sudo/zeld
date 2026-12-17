// SPDX-License-Identifier: AGPL-3.0-or-later
// Decorative dark panel with a headline and blurred light streaks for auth screens.
import React from 'react';
import s from './AuthVisual.module.css';

export const AuthVisual: React.FC<{ headline: string }> = ({ headline }) => (
  <div className={s.visual}>
    <p className={s.headline}>{headline}</p>
    <div className={s.streaks} aria-hidden="true">
      <span className={`${s.streak} ${s.streak1}`} />
      <span className={`${s.streak} ${s.streak2}`} />
      <span className={`${s.streak} ${s.streak3}`} />
      <span className={`${s.streak} ${s.streak4}`} />
      <span className={`${s.streak} ${s.streak5}`} />
    </div>
  </div>
);
