// SPDX-License-Identifier: AGPL-3.0-or-later
// Who the employee is in the company. Only the accountant can change it.
import React from 'react';
import { Card } from '../../../../../shared/ui/Card/Card';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { useAuthStore } from '../../../../auth';
import { EmployeeProfile } from '../../../domain/employeeTypes';
import s from './ProfileCard.module.css';

export const ProfileCard: React.FC<{ profile: EmployeeProfile }> = ({ profile }) => {
  const user = useAuthStore((state) => state.user);

  return (
    <Card title="Profile">
      <div className={s.grid}>
        <TextField label="Full name" value={profile.fullName} disabled />
        <TextField label="Job title" value={profile.jobTitle ?? '—'} disabled />
        <TextField label="Company" value={user?.companyName ?? ''} disabled />
        <TextField label="Login" value={user?.login ?? ''} disabled />
      </div>
    </Card>
  );
};
