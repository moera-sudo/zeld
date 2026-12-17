// SPDX-License-Identifier: AGPL-3.0-or-later
// All pages of the app and who can open them.
import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { CheckSquare, ScrollText, Send, Settings, UserRound, Users, Wallet } from 'lucide-react';
import { AccountPage, WalletStatus } from '../../features/account';
import { LoginPage } from '../../features/auth';
import { EmployeePage } from '../../features/employee';
import { InvitePage } from '../../features/invites';
import { JournalPage } from '../../features/journal';
import { PayoutsPage } from '../../features/payouts';
import { AdminApprovalsPage, SalarySettingsModal, usePayrollPeriods } from '../../features/payroll';
import { AdminSettingsPage } from '../../features/settings';
import { SetupNotice, SetupPage } from '../../features/setup';
import { AdminUsersPage } from '../../features/users';
import { AdminLayout, WorkspaceLink } from '../layouts/AdminLayout/AdminLayout';
import { NetworkStatus } from '../layouts/AdminLayout/NetworkStatus';
import { PublicLayout } from '../layouts/PublicLayout/PublicLayout';
import { SessionGate } from '../providers/SessionGate';
import { RequireCompletedSetup, RequireRole } from './guards';

const ACCOUNT_PATH = '/app/account';
const EMPLOYEE_LINKS: WorkspaceLink[] = [{ to: '/me', label: 'My account', icon: UserRound }];

const AccountantWorkspace: React.FC = () => {
  const { data: periods } = usePayrollPeriods();
  const draftCount = periods?.filter((period) => period.status === 'draft').length;
  const links: WorkspaceLink[] = [
    { to: ACCOUNT_PATH, label: 'Account', icon: Wallet },
    { to: '/app/users', label: 'Users', icon: Users },
    { to: '/app/payroll', label: 'Payroll', icon: CheckSquare, counter: draftCount },
    { to: '/app/payouts', label: 'Payouts', icon: Send },
    { to: '/app/journal', label: 'Journal', icon: ScrollText },
    { to: '/app/settings', label: 'Settings', icon: Settings },
  ];
  const status = (
    <>
      <WalletStatus accountPath={ACCOUNT_PATH} />
      <NetworkStatus />
    </>
  );
  return <AdminLayout label="Accountant" links={links} status={status} />;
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
              <Route index element={<Navigate to={ACCOUNT_PATH} replace />} />
              <Route path="account" element={<AccountPage />} />
              <Route
                path="users"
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
          <Route path="/me" element={<AdminLayout label="Employee" links={EMPLOYEE_LINKS} />}>
            <Route index element={<EmployeePage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  </SessionGate>
);
