// SPDX-License-Identifier: AGPL-3.0-or-later
// Zcash network and the live connection of the wallet service.
import React from 'react';
import { Card } from '../../../../../shared/ui/Card/Card';
import { NetworkPanel } from '../NetworkPanel/NetworkPanel';

export const TabNetwork: React.FC = () => (
  <Card
    title="Zcash network and lightwalletd"
    description="Blockchain connection for scanning and sending. The lightwalletd address is set on the server."
  >
    <NetworkPanel />
  </Card>
);
