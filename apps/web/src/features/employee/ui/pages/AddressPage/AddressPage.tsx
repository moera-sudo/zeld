// SPDX-License-Identifier: AGPL-3.0-or-later
// The shielded address that receives the salary.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { AddressCard } from '../../components/AddressCard/AddressCard';
import { usePayoutAddress } from '../../hooks/useEmployee';

export const AddressPage: React.FC = () => {
  const address = usePayoutAddress();
  return (
    <>
      <PageHeader title="Address" />
      <QueryState query={address} errorTitle="The address is not loaded">
        {(data) => <AddressCard address={data} />}
      </QueryState>
    </>
  );
};
