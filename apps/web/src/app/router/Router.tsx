import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { LoginPage, useAuthStore, useLogout } from '../../features/auth';
import { AdminApprovalsPage } from '../../features/payroll';
import { AdminSettingsPage } from '../../features/settings';
import { SetupPage } from '../../features/setup';
import { AdminUsersPage } from '../../features/users';
import { Role } from '../../shared/domain/types';
import { Button, Card } from '../../shared/ui/primitives';
import { AdminLayout } from '../layouts/AdminLayout';
import { PublicLayout } from '../layouts/PublicLayout';

const RoleGuard: React.FC<{ allow: Role[]; children: React.ReactNode }> = ({
  allow,
  children,
}) => {
  const user = useAuthStore((s) => s.user);
  if (!user) return <Navigate to="/login" replace />;
  if (!allow.includes(user.role)) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <Card className="max-w-sm space-y-3 text-center">
          <div className="text-lg font-semibold text-rose-400">403 — Нет доступа</div>
          <p className="text-sm text-gray-400">У вашей роли нет прав на этот раздел.</p>
        </Card>
      </div>
    );
  }
  return <>{children}</>;
};

const RoleStubPage: React.FC<{ title: string }> = ({ title }) => {
  const user = useAuthStore((s) => s.user);
  const logout = useLogout();
  return (
    <div className="mx-auto mt-16 max-w-lg px-4">
      <Card className="space-y-4">
        <h1 className="text-xl font-semibold text-white">{title}</h1>
        <p className="text-sm text-gray-400">
          Вы вошли как <b className="text-white">{user?.name}</b> ({user?.role}) — компания{' '}
          {user?.companyName}.
        </p>
        <Button variant="secondary" onClick={logout}>
          Выйти
        </Button>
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

      {/* Контур Администратора */}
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

      {/* Заглушки Бухгалтера и Сотрудника — следующие этапы */}
      <Route
        path="/app"
        element={
          <RoleGuard allow={['accountant']}>
            <RoleStubPage title="Кабинет Бухгалтера — Обзор" />
          </RoleGuard>
        }
      />
      <Route
        path="/me"
        element={
          <RoleGuard allow={['employee']}>
            <RoleStubPage title="Кабинет Сотрудника — Мои выплаты" />
          </RoleGuard>
        }
      />

      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  </BrowserRouter>
);