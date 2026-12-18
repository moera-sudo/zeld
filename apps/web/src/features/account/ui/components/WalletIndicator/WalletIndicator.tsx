// SPDX-License-Identifier: AGPL-3.0-or-later
// State of the company wallet in the top bar, a link to the wallet page.
import React from 'react';
import { Wallet } from 'lucide-react';
import { getProblemText } from '../../../../../shared/domain/problemTexts';
import { StatusIndicator } from '../../../../../shared/ui/StatusIndicator/StatusIndicator';
import { useAccountHealth } from '../../hooks/useAccount';

// Short names of the main reason, the full text is shown on hover and on the wallet page
const LABELS: Record<string, string> = {
  wallet_locked: 'Wallet locked',
  insufficient_funds: 'Not enough money',
  funds_pending: 'Money arriving',
  wallet_syncing: 'Wallet catching up',
  network_unreachable: 'No network',
  wallet_not_initialized: 'No wallet',
};

export const WalletIndicator: React.FC<{ walletPath: string }> = ({ walletPath }) => {
  const { data: health, isError } = useAccountHealth();
  if (isError)
    return <StatusIndicator to={walletPath} icon={Wallet} text="Wallet offline" tone="problem" />;
  if (!health) return null;

  const [problem] = health.problems;
  if (health.ok || !problem) {
    return <StatusIndicator to={walletPath} icon={Wallet} text="Wallet active" tone="ok" />;
  }
  return (
    <StatusIndicator
      to={walletPath}
      icon={Wallet}
      text={LABELS[problem.code] ?? 'Wallet needs attention'}
      tone={problem.resolution === 'wait' ? 'warning' : 'problem'}
      details={getProblemText(problem, 'accountant')}
    />
  );
};
