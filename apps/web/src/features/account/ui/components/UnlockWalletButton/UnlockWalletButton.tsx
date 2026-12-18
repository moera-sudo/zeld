// SPDX-License-Identifier: AGPL-3.0-or-later
// Asks for the wallet password and unlocks the company wallet, so payouts can go out again.
import React, { useState } from 'react';
import { Unlock } from 'lucide-react';
import { Button } from '../../../../../shared/ui/Button/Button';
import { PasswordPromptModal } from '../../../../../shared/ui/PasswordPromptModal/PasswordPromptModal';
import { useWalletLock } from '../../hooks/useAccount';

export const UnlockWalletButton: React.FC<{ size?: 'md' | 'sm' }> = ({ size }) => {
  const { unlock } = useWalletLock();
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Button size={size} onClick={() => setIsOpen(true)}>
        <Unlock size={16} /> Unlock
      </Button>
      <PasswordPromptModal
        open={isOpen}
        title="Unlock wallet"
        summary="Enter the wallet password. It is not your login password."
        label="Wallet password"
        confirmLabel="Unlock"
        onConfirm={unlock}
        onClose={() => setIsOpen(false)}
      />
    </>
  );
};
