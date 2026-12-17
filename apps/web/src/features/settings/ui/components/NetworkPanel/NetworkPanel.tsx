// SPDX-License-Identifier: AGPL-3.0-or-later
// The Zcash network of the server and the live connection of the wallet service.
import React from 'react';
import { NetworkOption } from '../../../../../shared/ui/NetworkOption/NetworkOption';
import { useNetworkConnection } from '../../hooks/useSettings';
import { ConnectionStats } from '../ConnectionStats/ConnectionStats';
import s from './NetworkPanel.module.css';

export const NetworkPanel: React.FC = () => {
  const { data: connection } = useNetworkConnection();
  const network = connection?.network;

  return (
    <>
      <div className={s.options}>
        <NetworkOption
          name="Testnet (TAZ)"
          description="Zcash test chain for safely testing payouts and reports."
          selected={network === 'testnet'}
        />
        <NetworkOption
          name="Mainnet (ZEC)"
          description="Disabled until an independent security audit is passed."
          locked
        />
      </div>
      <ConnectionStats />
    </>
  );
};
