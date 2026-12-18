// SPDX-License-Identifier: AGPL-3.0-or-later
// All pages of the app and who can open them.
import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  CheckSquare,
  FileText,
  Gift,
  ScrollText,
  Send,
  Settings,
  UserRound,
  Users,
  Wallet,
} from 'lucide-react';
import { AccountPage, UnlockWalletButton, WalletIndicator } from '../../features/account';
import { LoginPage } from '../../features/auth';
import { BonusesPage } from '../../features/bonuses';
import { DocumentsPage, PayslipButton } from '../../features/documents';
import {
  AddressPage,
  EMPLOYEE_PATHS,
  EmployeeHome,
  MyPayoutsPage,
  PayoutIndicator,
  ProfilePage,
} from '../../features/employee';
import { InvitePage } from '../../features/invites';
import { JournalPage } from '../../features/journal';
import { NotificationsPanel } from '../../features/notifications';
import { PayoutsPage, PayslipSlot } from '../../features/payouts';
import { AdminApprovalsPage, SalarySettingsModal, usePayrollPeriods } from '../../features/payroll';
import { ReportsPage } from '../../features/reports';
import { AdminSettingsPage, ExtraSettingsTab } from '../../features/settings';
import { SetupNotice, SetupPage } from '../../features/setup';
import { AdminUsersPage } from '../../features/users';
import { VerifyPage } from '../../features/verify';
import { ZnsBindingsCard } from '../../features/zns';
import { ButtonLink } from '../../shared/ui/Button/ButtonLink';
import { ProblemSettings } from '../../shared/ui/ProblemNote/problemSettings';
import { ProblemProvider } from '../../shared/ui/ProblemNote/ProblemProvider';
import { AdminLayout, WorkspaceLink } from '../layouts/AdminLayout/AdminLayout';
import { PublicLayout } from '../layouts/PublicLayout/PublicLayout';
import { SessionGate } from '../providers/SessionGate';
import { RequireCompletedSetup, RequireRole } from './guards';

const WALLET_PATH = '/app/wallet';
const EMPLOYEE_LINKS: WorkspaceLink[] = [
  { to: EMPLOYEE_PATHS.profile, label: 'Profile', icon: UserRound },
  { to: EMPLOYEE_PATHS.address, label: 'Address', icon: Wallet },
  { to: EMPLOYEE_PATHS.payouts, label: 'Payouts', icon: Send },
  { to: EMPLOYEE_PATHS.documents, label: 'Documents', icon: FileText },
];

// What each workspace offers next to a problem, e.g. a button that unlocks the wallet
const ACCOUNTANT_PROBLEMS: ProblemSettings = {
  audience: 'accountant',
  actions: {
    top_up: <ButtonLink to={WALLET_PATH}>Top up</ButtonLink>,
    unlock_wallet: <UnlockWalletButton size="sm" />,
  },
};
const COMPANY_PAYSLIP: PayslipSlot = (payoutId) => (
  <PayslipButton payoutId={payoutId} owner="company" />
);

const SETTINGS_TABS: ExtraSettingsTab[] = [
  {
    id: 'notifications',
    label: 'Notifications',
    icon: <Bell size={16} />,
    content: <NotificationsPanel />,
  },
];

const EMPLOYEE_PROBLEMS: ProblemSettings = {
  audience: 'employee',
  actions: { employee: <ButtonLink to={EMPLOYEE_PATHS.address}>Open address</ButtonLink> },
};

const AccountantWorkspace: React.FC = () => {
  const { data: periods } = usePayrollPeriods();
  const draftCount = periods?.filter((period) => period.status === 'draft').length;
  const links: WorkspaceLink[] = [
    { to: WALLET_PATH, label: 'Wallet', icon: Wallet },
    { to: '/app/employees', label: 'Employees', icon: Users },
    { to: '/app/payroll', label: 'Payroll', icon: CheckSquare, counter: draftCount },
    { to: '/app/bonuses', label: 'Bonuses', icon: Gift },
    { to: '/app/payouts', label: 'Payouts', icon: Send },
    { to: '/app/journal', label: 'Journal', icon: ScrollText },
    { to: '/app/reports', label: 'Reports', icon: BarChart3 },
    { to: '/app/settings', label: 'Settings', icon: Settings },
  ];
  return (
    <ProblemProvider value={ACCOUNTANT_PROBLEMS}>
      <AdminLayout
        role="Accountant"
        links={links}
        status={<WalletIndicator walletPath={WALLET_PATH} />}
      />
    </ProblemProvider>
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
          <Route path="/verify" element={<VerifyPage />} />
        </Route>

        <Route element={<RequireRole role="accountant" />}>
          <Route element={<RequireCompletedSetup />}>
            <Route path="/app" element={<AccountantWorkspace />}>
              <Route index element={<Navigate to={WALLET_PATH} replace />} />
              <Route path="wallet" element={<AccountPage />} />
              <Route
                path="employees"
                element={
                  <AdminUsersPage salaryEditor={SalarySettingsModal} footer={<ZnsBindingsCard />} />
                }
              />
              <Route path="payroll" element={<AdminApprovalsPage />} />
              <Route path="bonuses" element={<BonusesPage />} />
              <Route path="payouts" element={<PayoutsPage payslip={COMPANY_PAYSLIP} />} />
              <Route path="journal" element={<JournalPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<AdminSettingsPage extraTabs={SETTINGS_TABS} />} />
            </Route>
          </Route>
        </Route>

        <Route element={<RequireRole role="employee" />}>
          <Route
            path="/me"
            element={
              <ProblemProvider value={EMPLOYEE_PROBLEMS}>
                <AdminLayout role="Employee" links={EMPLOYEE_LINKS} status={<PayoutIndicator />} />
              </ProblemProvider>
            }
          >
            <Route index element={<EmployeeHome />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="address" element={<AddressPage />} />
            <Route path="payouts" element={<MyPayoutsPage />} />
            <Route path="documents" element={<DocumentsPage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  </SessionGate>
);
