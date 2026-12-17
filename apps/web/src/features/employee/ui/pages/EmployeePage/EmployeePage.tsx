// SPDX-License-Identifier: AGPL-3.0-or-later
// Cabinet of an employee: own profile and the payout address.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { AddressCard } from '../../components/AddressCard/AddressCard';
import { ProfileCard } from '../../components/ProfileCard/ProfileCard';
import { useEmployeeProfile, usePayoutAddress } from '../../hooks/useEmployee';

export const EmployeePage: React.FC = () => {
  const profile = useEmployeeProfile();
  const address = usePayoutAddress();

  return (
    <>
      <PageHeader title="My account" description="Your profile and where your salary is sent" />
      <QueryState query={profile} errorTitle="The profile is not loaded">
        {(data) => <ProfileCard profile={data} />}
      </QueryState>
      <QueryState query={address} errorTitle="The address is not loaded">
        {(data) => <AddressCard address={data} />}
      </QueryState>
    </>
  );
};
