// SPDX-License-Identifier: AGPL-3.0-or-later
// Balance, top-up address and the lock of the company wallet.
import React from 'react';
import { Lock } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { AddressChip } from '../../../../../shared/ui/AddressChip/AddressChip';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { TazAmount } from '../../../../../shared/ui/TazAmount/TazAmount';
import { CompanyAccount } from '../../../domain/accountTypes';
import { useTopUpAddress, useWalletLock } from '../../hooks/useAccount';
import { UnlockWalletButton } from '../UnlockWalletButton/UnlockWalletButton';
import s from './WalletCard.module.css';

const LockButton: React.FC<{ locked: boolean }> = ({ locked }) => {
  const { lock } = useWalletLock();
  if (locked) return <UnlockWalletButton />;

  return (
    <>
      <Button variant="secondary" loading={lock.isPending} onClick={() => lock.mutate()}>
        {!lock.isPending && <Lock size={16} />} Lock
      </Button>
      <ErrorNotice error={lock.error} />
    </>
  );
};

export const WalletCard: React.FC<{ account: CompanyAccount }> = ({ account }) => {
  const { data: address } = useTopUpAddress();

  return (
    <Card title="Balance" actions={<TazAmount amount={account.spendable} size="lg" />}>
      <div className={s.body}>
        {account.pending > 0n && (
          <p className={s.pending}>+{formatCoins(account.pending, 8)} TAZ pending</p>
        )}
        <div className={s.row}>
          {address ? <AddressChip address={address.address} /> : <span />}
          <LockButton locked={account.locked} />
        </div>
        {account.locked && <p className={s.stopped}>Payouts are stopped</p>}
      </div>
    </Card>
  );
};
