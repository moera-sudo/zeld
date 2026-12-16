import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { LoginPage, useAuthStore, useLogout } from '../../features/auth';
import { SetupPage } from '../../features/setup';
import { Role } from '../../shared/domain/types';
import { Button, Card } from '../../shared/ui/primitives';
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
        <Card className="max-w-sm text-center space-y-3">
          <div className="text-lg font-semibold text-rose-400">403 — Нет доступа</div>
          <p className="text-sm text-gray-400">У вашей роли нет прав на этот раздел.</p>
        </Card>
      </div>
    );
  }
  return <>{children}</>;
};

// Временные заглушки кабинетов (пока пишем следующие фичи)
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

      <Route
        path="/admin/settings"
        element={
          <RoleGuard allow={['admin']}>
            <RoleStubPage title="Кабинет Администратора — Настройки" />
          </RoleGuard>
        }
      />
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