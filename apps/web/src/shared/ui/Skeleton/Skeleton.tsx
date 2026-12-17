// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import s from './Skeleton.module.css';

export const Skeleton: React.FC<{ height?: number }> = ({ height = 192 }) => (
  <div className={s.skeleton} style={{ height }} aria-busy="true" aria-label="Loading" />
);
