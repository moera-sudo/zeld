// SPDX-License-Identifier: AGPL-3.0-or-later
// Whether the salary can reach the employee, shown in the top bar.
import React from 'react';
import { Wallet } from 'lucide-react';
import {
  StatusIndicator,
  StatusTone,
} from '../../../../../shared/ui/StatusIndicator/StatusIndicator';
import { EMPLOYEE_PATHS } from '../../../domain/employeePaths';
import { EmployeeStatus } from '../../../domain/employeeTypes';
import { useEmployeeProfile } from '../../hooks/useEmployee';

const STATES: Record<EmployeeStatus, { text: string; tone: StatusTone }> = {
  active: { text: 'Payouts active', tone: 'ok' },
  pending_verification: { text: 'Confirm address', tone: 'problem' },
  invited: { text: 'Confirm address', tone: 'problem' },
  paused: { text: 'Payouts paused', tone: 'problem' },
  // Never shown: a dismissed employee cannot sign in
  dismissed: { text: 'Dismissed', tone: 'problem' },
};

export const PayoutIndicator: React.FC = () => {
  const { data: profile } = useEmployeeProfile();
  if (!profile) return null;
  return <StatusIndicator to={EMPLOYEE_PATHS.address} icon={Wallet} {...STATES[profile.status]} />;
};
