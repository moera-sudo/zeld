// SPDX-License-Identifier: AGPL-3.0-or-later
// All pages of the app and who can open them.
import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { CheckSquare, ScrollText, Send, Settings, UserRound, Users, Wallet } from 'lucide-react';
import { AccountPage, WalletIndicator } from '../../features/account';
import { LoginPage } from '../../features/auth';
import {
  AddressPage,
  EMPLOYEE_PATHS,
  EmployeeHome,
  PayoutIndicator,
  ProfilePage,
} from '../../features/employee';
import { InvitePage } from '../../features/invites';
import { JournalPage } from '../../features/journal';
import { PayoutsPage } from '../../features/payouts';
import { AdminApprovalsPage, SalarySettingsModal, usePayrollPeriods } from '../../features/payroll';
import { AdminSettingsPage } from '../../features/settings';
import { SetupNotice, SetupPage } from '../../features/setup';
import { AdminUsersPage } from '../../features/users';
import { AdminLayout, WorkspaceLink } from '../layouts/AdminLayout/AdminLayout';
import { PublicLayout } from '../layouts/PublicLayout/PublicLayout';
import { SessionGate } from '../providers/SessionGate';
import { RequireCompletedSetup, RequireRole } from './guards';

const WALLET_PATH = '/app/wallet';
const EMPLOYEE_LINKS: WorkspaceLink[] = [
  { to: EMPLOYEE_PATHS.profile, label: 'Profile', icon: UserRound },
  { to: EMPLOYEE_PATHS.address, label: 'Address', icon: Wallet },
];

const AccountantWorkspace: React.FC = () => {
  const { data: periods } = usePayrollPeriods();
  const draftCount = periods?.filter((period) => period.status === 'draft').length;
  const links: WorkspaceLink[] = [
    { to: WALLET_PATH, label: 'Wallet', icon: Wallet },
    { to: '/app/employees', label: 'Employees', icon: Users },
    { to: '/app/payroll', label: 'Payroll', icon: CheckSquare, counter: draftCount },
    { to: '/app/payouts', label: 'Payouts', icon: Send },
    { to: '/app/journal', label: 'Journal', icon: ScrollText },
    { to: '/app/settings', label: 'Settings', icon: Settings },
  ];
  return (
    <AdminLayout
      role="Accountant"
      links={links}
      status={<WalletIndicator walletPath={WALLET_PATH} />}
    />
  );
};

export const AppRouter: React.FC = () => (
  <SessionGate>
    <BrowserRouter>
      <Routes>
        <Route element={<PublicLayout />}>
          <Route path="/setup" element={<SetupPage />} />
          <Route path="/login" element={<LoginPage notice={<SetupNotice />} />} />
          <Route path="/invite" element={<InvitePage />} />
        </Route>

        <Route element={<RequireRole role="accountant" />}>
          <Route element={<RequireCompletedSetup />}>
            <Route path="/app" element={<AccountantWorkspace />}>
              <Route index element={<Navigate to={WALLET_PATH} replace />} />
              <Route path="wallet" element={<AccountPage />} />
              <Route
                path="employees"
                element={<AdminUsersPage salaryEditor={SalarySettingsModal} />}
              />
              <Route path="payroll" element={<AdminApprovalsPage />} />
              <Route path="payouts" element={<PayoutsPage />} />
              <Route path="journal" element={<JournalPage />} />
              <Route path="settings" element={<AdminSettingsPage />} />
            </Route>
          </Route>
        </Route>

        <Route element={<RequireRole role="employee" />}>
          <Route
            path="/me"
            element={
              <AdminLayout role="Employee" links={EMPLOYEE_LINKS} status={<PayoutIndicator />} />
            }
          >
            <Route index element={<EmployeeHome />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="address" element={<AddressPage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  </SessionGate>
);
