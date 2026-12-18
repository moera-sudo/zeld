// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 2: the network and the live connection of the wallet service.
import React from 'react';
import { NetworkPanel, useNetworkConnection } from '../../../../settings';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { StepLayout } from '../StepLayout/StepLayout';

export const StepNetwork: React.FC<{ onNext: () => void }> = ({ onNext }) => {
  const { data: connection, isError } = useNetworkConnection();

  return (
    <StepLayout
      step={2}
      total={SETUP_TOTAL_STEPS}
      title="Zcash network"
      primary={{ label: 'Next', disabled: isError || !connection?.connected, onClick: onNext }}
    >
      <NetworkPanel />
    </StepLayout>
  );
};
