// SPDX-License-Identifier: AGPL-3.0-or-later
// Warns in the top bar that the wallet is locked and payouts are stopped.
import React from 'react';
import { Link } from 'react-router-dom';
import { useCompanyAccount } from '../../hooks/useAccount';
import s from './WalletStatus.module.css';

export const WalletStatus: React.FC<{ accountPath: string }> = ({ accountPath }) => {
  const { data: account } = useCompanyAccount();
  if (!account?.locked) return null;

  return (
    <Link to={accountPath} className={s.status}>
      <span className={s.dot} />
      Wallet locked, payouts stopped
    </Link>
  );
};
