// SPDX-License-Identifier: AGPL-3.0-or-later
// Who the employee is in the company and whether payouts can reach them.
import React from 'react';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Card } from '../../../../../shared/ui/Card/Card';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { useAuthStore } from '../../../../auth';
import { EmployeeProfile, EmployeeStatus } from '../../../domain/employeeTypes';
import s from './ProfileCard.module.css';

const STATUS: Record<EmployeeStatus, { label: string; tone: BadgeTone }> = {
  invited: { label: 'Invited', tone: 'warning' },
  pending_verification: { label: 'Confirm your address', tone: 'warning' },
  active: { label: 'Receives payouts', tone: 'success' },
  paused: { label: 'Payouts paused by the company', tone: 'danger' },
};

export const ProfileCard: React.FC<{ profile: EmployeeProfile }> = ({ profile }) => {
  const user = useAuthStore((state) => state.user);
  const status = STATUS[profile.status];

  return (
    <Card title="Profile" actions={<Badge tone={status.tone}>{status.label}</Badge>}>
      <div className={s.grid}>
        <TextField label="Full name" value={profile.fullName} disabled />
        <TextField label="Job title" value={profile.jobTitle ?? '—'} disabled />
        <TextField label="Company" value={user?.companyName ?? ''} disabled />
        <TextField label="Login" value={user?.login ?? ''} disabled />
      </div>
    </Card>
  );
};
