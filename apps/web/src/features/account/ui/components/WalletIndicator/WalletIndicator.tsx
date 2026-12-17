// SPDX-License-Identifier: AGPL-3.0-or-later
// State of the company wallet in the top bar, a link to the wallet page.
import React from 'react';
import { Link } from 'react-router-dom';
import { Wallet } from 'lucide-react';
import { CompanyAccount } from '../../../domain/accountTypes';
import { useCompanyAccount } from '../../hooks/useAccount';
import s from './WalletIndicator.module.css';

const describe = (account: CompanyAccount | undefined, isError: boolean) => {
  if (isError || (account && !account.connected)) return { text: 'Wallet offline', ok: false };
  if (account?.locked) return { text: 'Wallet locked', ok: false };
  return { text: 'Wallet active', ok: true };
};

export const WalletIndicator: React.FC<{ walletPath: string }> = ({ walletPath }) => {
  const { data: account, isError } = useCompanyAccount();
  if (!account && !isError) return null;

  const { text, ok } = describe(account, isError);
  return (
    <Link to={walletPath} className={`${s.indicator} ${ok ? '' : s.problem}`}>
      <Wallet size={18} />
      {text}
    </Link>
  );
};
