// SPDX-License-Identifier: AGPL-3.0-or-later
// Access rules of the routes. The API checks every request by itself, this is only navigation.
import React from 'react';
import { Navigate, Outlet, useNavigate } from 'react-router-dom';
import { getHomePathByRole, useAuthStore } from '../../features/auth';
import { useSetupStatus } from '../../features/setup';
import { Role } from '../../shared/domain/types';
import { Button } from '../../shared/ui/Button/Button';
import { Card } from '../../shared/ui/Card/Card';
import { Loader } from '../../shared/ui/Loader/Loader';
import { PublicCanvas } from '../layouts/PublicLayout/PublicLayout';
import s from './Router.module.css';

export const RequireRole: React.FC<{ role: Role }> = ({ role }) => {
  const user = useAuthStore((state) => state.user);
  const navigate = useNavigate();

  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== role) {
    return (
      <div className={s.center}>
        <Card
          className={s.panel}
          title={<span className={s.denied}>403 — Access denied</span>}
          description="Your role does not have access to this section."
        >
          <div className={s.actions}>
            <Button
              variant="secondary"
              onClick={() => navigate(getHomePathByRole(user.role), { replace: true })}
            >
              Go to my page
            </Button>
          </div>
        </Card>
      </div>
    );
  }
  return <Outlet />;
};

export const RequireCompletedSetup: React.FC = () => {
  const { data: setup, error } = useSetupStatus();

  if (setup?.step === 'completed') return <Outlet />;
  // The setup page also explains why the status is not available
  if (setup || error) return <Navigate to="/setup" replace />;
  return (
    <PublicCanvas>
      <Loader />
    </PublicCanvas>
  );
};
