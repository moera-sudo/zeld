// SPDX-License-Identifier: AGPL-3.0-or-later
// Whether the salary can reach the employee, shown in the top bar.
import React from 'react';
import { Wallet } from 'lucide-react';
import { StatusIndicator } from '../../../../../shared/ui/StatusIndicator/StatusIndicator';
import { EMPLOYEE_PATHS } from '../../../domain/employeePaths';
import { EmployeeStatus } from '../../../domain/employeeTypes';
import { useEmployeeProfile } from '../../hooks/useEmployee';

const STATES: Record<EmployeeStatus, { text: string; ok: boolean }> = {
  active: { text: 'Payouts active', ok: true },
  pending_verification: { text: 'Confirm address', ok: false },
  invited: { text: 'Confirm address', ok: false },
  paused: { text: 'Payouts paused', ok: false },
};

export const PayoutIndicator: React.FC = () => {
  const { data: profile } = useEmployeeProfile();
  if (!profile) return null;
  return <StatusIndicator to={EMPLOYEE_PATHS.address} icon={Wallet} {...STATES[profile.status]} />;
};
