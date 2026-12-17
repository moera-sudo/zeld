// SPDX-License-Identifier: AGPL-3.0-or-later
// Unlocks the wallet with its password after a restart, or locks it to stop all payouts.
import React, { useState } from 'react';
import { Lock, Unlock } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { Badge } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PasswordPromptModal } from '../../../../../shared/ui/PasswordPromptModal/PasswordPromptModal';
import { useWalletLock } from '../../hooks/useAccount';
import s from './WalletLockCard.module.css';

export const WalletLockCard: React.FC<{ locked: boolean }> = ({ locked }) => {
  const { unlock, lock } = useWalletLock();
  const [isUnlocking, setIsUnlocking] = useState(false);

  return (
    <Card
      title="Spending key"
      description="The key is decrypted only inside the wallet service and never leaves it."
      actions={
        locked ? <Badge tone="danger">Locked</Badge> : <Badge tone="success">Unlocked</Badge>
      }
    >
      <div className={s.body}>
        {locked ? (
          <Notice tone="warning" title="Payouts are stopped">
            The wallet is locked after every restart of the server. Enter the wallet password to
            continue payouts.
          </Notice>
        ) : (
          <Notice tone="info">
            Lock the wallet to stop all payouts at once, for example when you suspect a leak.
          </Notice>
        )}
        {lock.error && <Notice tone="error">{getErrorMessage(lock.error)}</Notice>}
        <div className={s.footer}>
          {locked ? (
            <Button onClick={() => setIsUnlocking(true)}>
              <Unlock size={16} /> Unlock wallet
            </Button>
          ) : (
            <Button variant="danger" loading={lock.isPending} onClick={() => lock.mutate()}>
              {!lock.isPending && <Lock size={16} />} Lock wallet
            </Button>
          )}
        </div>
      </div>

      <PasswordPromptModal
        open={isUnlocking}
        title="Unlock the wallet"
        summary="The wallet password was set during the setup. It differs from the login password."
        label="Wallet password"
        hint="It passes to the wallet service only and is never stored."
        confirmLabel="Unlock"
        onConfirm={unlock}
        onClose={() => setIsUnlocking(false)}
      />
    </Card>
  );
};
