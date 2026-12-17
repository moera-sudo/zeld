// SPDX-License-Identifier: AGPL-3.0-or-later
// Balance and the top-up address of the company wallet.
import React from 'react';
import { formatCoins } from '../../../../../shared/domain/money';
import { AddressChip } from '../../../../../shared/ui/AddressChip/AddressChip';
import { Card } from '../../../../../shared/ui/Card/Card';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { TazAmount } from '../../../../../shared/ui/TazAmount/TazAmount';
import { CompanyAccount } from '../../../domain/accountTypes';
import { useTopUpAddress } from '../../hooks/useAccount';
import s from './WalletCard.module.css';

const formatHeight = (height: number) => height.toLocaleString('en-US');

export const WalletCard: React.FC<{ account: CompanyAccount }> = ({ account }) => {
  const address = useTopUpAddress();

  return (
    <Card
      title="Company shielded wallet"
      description="Payouts are sent from this balance. The seed phrase is never stored in plaintext."
      actions={<TazAmount amount={account.spendable} size="lg" />}
    >
      <QueryState query={address} errorTitle="The top-up address is not loaded">
        {({ address: unifiedAddress }) => (
          <div className={s.addressPanel}>
            <div className={s.address}>
              <span className={s.addressLabel}>Unified address for top-ups</span>
              <AddressChip address={unifiedAddress} />
            </div>
          </div>
        )}
      </QueryState>
      {account.pending > 0n && (
        <p className={s.pending}>
          {formatCoins(account.pending, 8)} TAZ more waits for confirmations.
        </p>
      )}
      <p className={s.stats}>
        <span>
          Network <b>{account.connected ? 'connected' : 'offline'}</b>
        </span>
        <span>
          Scanned <b>{formatHeight(account.scannedHeight)}</b> of{' '}
          <b>{formatHeight(account.chainHeight)}</b>
        </span>
        <span>
          Synchronized <b>{account.synced ? 'yes' : 'in progress'}</b>
        </span>
      </p>
    </Card>
  );
};
