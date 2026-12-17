// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { LoginPage, useAuthStore, useLogout } from '../../features/auth';
import { AdminApprovalsPage } from '../../features/payroll';
import { AdminSettingsPage } from '../../features/settings';
import { SetupPage } from '../../features/setup';
import { AdminUsersPage } from '../../features/users';
import { Role } from '../../shared/domain/types';
import { Button } from '../../shared/ui/Button/Button';
import { Card } from '../../shared/ui/Card/Card';
import { AdminLayout } from '../layouts/AdminLayout/AdminLayout';
import { PublicLayout } from '../layouts/PublicLayout/PublicLayout';
import s from './Router.module.css';

const RoleGuard: React.FC<{ allow: Role[]; children: React.ReactNode }> = ({
  allow,
  children,
}) => {
  const user = useAuthStore((st) => st.user);
  if (!user) return <Navigate to="/login" replace />;
  if (!allow.includes(user.role)) {
    return (
      <div className={s.center}>
        <Card
          className={s.panel}
          title={<span className={s.denied}>403 — Access denied</span>}
          description="Your role does not have access to this section."
        />
      </div>
    );
  }
  return <>{children}</>;
};

const RoleStubPage: React.FC<{ title: string }> = ({ title }) => {
  const user = useAuthStore((st) => st.user);
  const logout = useLogout();
  return (
    <div className={s.center}>
      <Card className={s.panel} title={title}>
        <p className={s.text}>
          Signed in as <b>{user?.name}</b> ({user?.role}) — company {user?.companyName}.
        </p>
        <div className={s.actions}>
          <Button variant="secondary" onClick={logout}>
            Sign out
          </Button>
        </div>
      </Card>
    </div>
  );
};

export const AppRouter: React.FC = () => (
  <BrowserRouter>
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/setup" element={<SetupPage />} />
        <Route path="/login" element={<LoginPage />} />
      </Route>

      {/* Administrator area */}
      <Route
        path="/admin"
        element={
          <RoleGuard allow={['admin']}>
            <AdminLayout />
          </RoleGuard>
        }
      >
        <Route index element={<Navigate to="/admin/settings" replace />} />
        <Route path="settings" element={<AdminSettingsPage />} />
        <Route path="users" element={<AdminUsersPage />} />
        <Route path="approvals" element={<AdminApprovalsPage />} />
      </Route>

      {/* Accountant and Employee stubs — upcoming stages */}
      <Route
        path="/app"
        element={
          <RoleGuard allow={['accountant']}>
            <RoleStubPage title="Accountant workspace — Overview" />
          </RoleGuard>
        }
      />
      <Route
        path="/me"
        element={
          <RoleGuard allow={['employee']}>
            <RoleStubPage title="Employee workspace — My payouts" />
          </RoleGuard>
        }
      />

      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  </BrowserRouter>
);