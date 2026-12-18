// SPDX-License-Identifier: AGPL-3.0-or-later
// Balance, top-up address and the lock of the company wallet.
import React, { useState } from 'react';
import { Lock, Unlock } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatCoins } from '../../../../../shared/domain/money';
import { AddressChip } from '../../../../../shared/ui/AddressChip/AddressChip';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PasswordPromptModal } from '../../../../../shared/ui/PasswordPromptModal/PasswordPromptModal';
import { TazAmount } from '../../../../../shared/ui/TazAmount/TazAmount';
import { CompanyAccount } from '../../../domain/accountTypes';
import { useTopUpAddress, useWalletLock } from '../../hooks/useAccount';
import s from './WalletCard.module.css';

const LockButton: React.FC<{ locked: boolean }> = ({ locked }) => {
  const { unlock, lock } = useWalletLock();
  const [isUnlocking, setIsUnlocking] = useState(false);

  return (
    <>
      {locked ? (
        <Button onClick={() => setIsUnlocking(true)}>
          <Unlock size={16} /> Unlock
        </Button>
      ) : (
        <Button variant="secondary" loading={lock.isPending} onClick={() => lock.mutate()}>
          {!lock.isPending && <Lock size={16} />} Lock
        </Button>
      )}
      {lock.error && <Notice tone="error">{getErrorMessage(lock.error)}</Notice>}
      <PasswordPromptModal
        open={isUnlocking}
        title="Unlock wallet"
        summary="Enter the wallet password. It is not your login password."
        label="Wallet password"
        confirmLabel="Unlock"
        onConfirm={unlock}
        onClose={() => setIsUnlocking(false)}
      />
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
