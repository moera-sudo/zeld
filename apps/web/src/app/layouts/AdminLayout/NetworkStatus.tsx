// SPDX-License-Identifier: AGPL-3.0-or-later
// Live state of the Zcash network in the top bar, the API gives it only to the accountant.
import React from 'react';
import { useNetworkConnection } from '../../../features/settings';
import s from './AdminLayout.module.css';

export const NetworkStatus: React.FC = () => {
  const { data, error } = useNetworkConnection();
  if (!data && !error) return null;

  const isOnline = !error && data?.connected;
  return (
    <span className={s.status}>
      <span className={`${s.statusDot} ${isOnline ? '' : s.statusOffline}`} />
      {isOnline
        ? `lightwalletd online • #${data.chainHeight.toLocaleString('en-US')}`
        : 'lightwalletd offline'}
    </span>
  );
};
