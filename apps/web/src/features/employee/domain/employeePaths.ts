// SPDX-License-Identifier: AGPL-3.0-or-later
// Pages of the employee cabinet and which of them needs attention first.
import { EmployeeStatus } from './employeeTypes';

export const EMPLOYEE_PATHS = {
  profile: '/me/profile',
  address: '/me/address',
  payouts: '/me/payouts',
  documents: '/me/documents',
} as const;

// Payouts wait for a confirmed address, so that page opens first until it is done
export const getEmployeeHome = (status: EmployeeStatus): string =>
  status === 'pending_verification' || status === 'invited'
    ? EMPLOYEE_PATHS.address
    : EMPLOYEE_PATHS.profile;
