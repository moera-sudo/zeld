// SPDX-License-Identifier: AGPL-3.0-or-later
// Own profile of the employee.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { ProfileCard } from '../../components/ProfileCard/ProfileCard';
import { useEmployeeProfile } from '../../hooks/useEmployee';

export const ProfilePage: React.FC = () => {
  const profile = useEmployeeProfile();
  return (
    <>
      <PageHeader title="Profile" />
      <QueryState query={profile} errorTitle="The profile is not loaded">
        {(data) => <ProfileCard profile={data} />}
      </QueryState>
    </>
  );
};
