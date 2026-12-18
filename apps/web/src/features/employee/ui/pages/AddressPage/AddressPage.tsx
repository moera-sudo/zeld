// SPDX-License-Identifier: AGPL-3.0-or-later
// The shielded address that receives the salary, directly or through a Zcash name.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { AddressCard } from '../../components/AddressCard/AddressCard';
import { ZnsCard } from '../../components/ZnsCard/ZnsCard';
import { usePayoutAddress, useZnsBinding } from '../../hooks/useEmployee';

export const AddressPage: React.FC = () => {
  const address = usePayoutAddress();
  const zns = useZnsBinding();

  return (
    <>
      <PageHeader title="Address" />
      <QueryState query={address} errorTitle="The address is not loaded">
        {(data) => <AddressCard address={data} />}
      </QueryState>
      <QueryState query={zns} errorTitle="The Zcash name is not loaded">
        {(data) => <ZnsCard binding={data} />}
      </QueryState>
    </>
  );
};
