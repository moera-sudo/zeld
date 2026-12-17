// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { CheckSquare, LogOut, Settings, Users } from 'lucide-react';
import { useAuthStore, useLogout } from '../../../features/auth';
import { usePayrollApprovals } from '../../../features/payroll/ui/hooks/usePayrollApprovals';
import { Badge } from '../../../shared/ui/Badge/Badge';
import s from './AdminLayout.module.css';

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `${s.link} ${isActive ? s.linkActive : ''}`;

const NavLabel: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span className={s.label}>
    <span className={s.labelText}>{children}</span>
  </span>
);

export const AdminLayout: React.FC = () => {
  const user = useAuthStore((st) => st.user);
  const logout = useLogout();
  const { data: periods } = usePayrollApprovals();

  const pendingCount = periods?.filter((p) => p.status === 'pending_approval').length ?? 0;

  return (
    <div className={s.root}>
      <div className={s.sidebarSlot}>
        <aside className={s.sidebar} aria-label="Main navigation">
          <div className={s.brand}>
            <span className={s.iconBox}>
              <span className={s.logo} aria-hidden="true">
                Z
              </span>
            </span>
            <NavLabel>
              <span className={s.brandName}>Zeld</span>
              <span className={s.brandRole}>Administrator</span>
            </NavLabel>
          </div>

          <nav className={s.nav}>
            <NavLink to="/admin/settings" className={linkCls}>
              <span className={s.iconBox}>
                <Settings className={s.icon} />
              </span>
              <NavLabel>Settings</NavLabel>
            </NavLink>
            <NavLink to="/admin/users" className={linkCls}>
              <span className={s.iconBox}>
                <Users className={s.icon} />
              </span>
              <NavLabel>Users</NavLabel>
            </NavLink>
            <NavLink to="/admin/approvals" className={linkCls}>
              <span className={s.iconBox}>
                <CheckSquare className={s.icon} />
                {pendingCount > 0 && <span className={s.counter}>{pendingCount}</span>}
              </span>
              <NavLabel>Approvals</NavLabel>
            </NavLink>
          </nav>

          <div className={s.account}>
            <div className={s.user}>
              <span className={s.iconBox}>
                <span className={s.avatar} aria-hidden="true">
                  {user?.name?.charAt(0).toUpperCase()}
                </span>
              </span>
              <NavLabel>
                <span className={s.userName}>{user?.name}</span>
                <span className={s.userLogin}>{user?.login}</span>
              </NavLabel>
            </div>
            <button type="button" onClick={logout} className={`${s.link} ${s.logout}`}>
              <span className={s.iconBox}>
                <LogOut className={s.icon} />
              </span>
              <NavLabel>Sign out</NavLabel>
            </button>
          </div>
        </aside>
      </div>

      <div className={s.content}>
        <header className={s.topbar}>
          <div className={s.company}>
            <span className={s.companyName}>{user?.companyName}</span>
            <Badge tone="warning">TESTNET</Badge>
          </div>
          <span className={s.status}>
            <span className={s.statusDot} />
            lightwalletd online • #3,185,110
          </span>
        </header>

        <main className={s.main}>
          <Outlet />
        </main>
      </div>
    </div>
  );
};
