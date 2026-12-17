// SPDX-License-Identifier: AGPL-3.0-or-later
// Company wallet of the accountant: balance, lock state and top-ups.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { TopUpCard } from '../../components/TopUpCard/TopUpCard';
import { WalletCard } from '../../components/WalletCard/WalletCard';
import { WalletLockCard } from '../../components/WalletLockCard/WalletLockCard';
import { useCompanyAccount } from '../../hooks/useAccount';

export const AccountPage: React.FC = () => {
  const account = useCompanyAccount();

  return (
    <>
      <PageHeader title="Company account" description="Balance, spending key and top-ups" />
      <QueryState query={account} errorTitle="The wallet is not available">
        {(data) => (
          <>
            <WalletCard account={data} />
            <WalletLockCard locked={data.locked} />
            <TopUpCard />
          </>
        )}
      </QueryState>
    </>
  );
};
