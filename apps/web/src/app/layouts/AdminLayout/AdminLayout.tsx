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

export const AdminLayout: React.FC = () => {
  const user = useAuthStore((st) => st.user);
  const logout = useLogout();
  const { data: periods } = usePayrollApprovals();

  const pendingCount = periods?.filter((p) => p.status === 'pending_approval').length ?? 0;

  return (
    <div className={s.root}>
      <aside className={s.sidebar}>
        <div className={s.brand}>
          <span className={s.brandName}>Zeld</span>
          <span className={s.brandLabel}>Administrator</span>
        </div>

        <nav className={s.nav}>
          <NavLink to="/admin/settings" className={linkCls}>
            <span className={s.linkLabel}>
              <Settings size={18} /> Settings
            </span>
          </NavLink>
          <NavLink to="/admin/users" className={linkCls}>
            <span className={s.linkLabel}>
              <Users size={18} /> Users
            </span>
          </NavLink>
          <NavLink to="/admin/approvals" className={linkCls}>
            <span className={s.linkLabel}>
              <CheckSquare size={18} /> Approvals
            </span>
            {pendingCount > 0 && <span className={s.counter}>{pendingCount}</span>}
          </NavLink>
        </nav>

        <div className={s.account}>
          <div className={s.user}>
            <span className={s.userName}>{user?.name}</span>
            <span className={s.userLogin}>{user?.login}</span>
          </div>
          <button type="button" onClick={logout} className={s.logout}>
            <LogOut size={18} /> Sign out
          </button>
        </div>
      </aside>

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
