// SPDX-License-Identifier: AGPL-3.0-or-later
// Full-screen workspace of a signed-in user: the navigation rail, the top bar and the page.
import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { LogOut, LucideIcon } from 'lucide-react';
import { useAuthStore, useLogout } from '../../../features/auth';
import { useSetupStatus } from '../../../features/setup';
import { getErrorMessage } from '../../../shared/domain/errors';
import { Badge } from '../../../shared/ui/Badge/Badge';
import s from './AdminLayout.module.css';

export interface WorkspaceLink {
  to: string;
  label: string;
  icon: LucideIcon;
  counter?: number;
}

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `${s.link} ${isActive ? s.linkActive : ''}`;

// Text that slides out when the rail is hovered
const NavLabel: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span className={s.label}>
    <span className={s.labelText}>{children}</span>
  </span>
);

export const AdminLayout: React.FC<{
  label: string;
  links: WorkspaceLink[];
  status?: React.ReactNode;
}> = ({ label, links, status }) => {
  const user = useAuthStore((state) => state.user);
  const { data: setup } = useSetupStatus();
  const logout = useLogout();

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
              <span className={s.brandRole}>{label}</span>
            </NavLabel>
          </div>

          <nav className={s.nav}>
            {links.map(({ to, label: text, icon: Icon, counter = 0 }) => (
              <NavLink key={to} to={to} className={linkCls}>
                <span className={s.iconBox}>
                  <Icon className={s.icon} />
                  {counter > 0 && <span className={s.counter}>{counter}</span>}
                </span>
                <NavLabel>{text}</NavLabel>
              </NavLink>
            ))}
          </nav>

          <div className={s.account}>
            <div className={s.user}>
              <span className={s.iconBox}>
                <span className={s.avatar} aria-hidden="true">
                  {user?.login.charAt(0).toUpperCase()}
                </span>
              </span>
              <NavLabel>
                <span className={s.userName}>{user?.login}</span>
                <span className={s.userLogin}>{label}</span>
              </NavLabel>
            </div>
            <button
              type="button"
              onClick={() => logout.mutate()}
              disabled={logout.isPending}
              className={`${s.link} ${s.logout}`}
            >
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
            {setup && <Badge tone="warning">{setup.network.toUpperCase()}</Badge>}
          </div>
          <div className={s.statusBar}>
            {logout.error && (
              <span className={s.error} role="alert">
                You are still signed in. {getErrorMessage(logout.error)}
              </span>
            )}
            {status}
          </div>
        </header>

        <main className={s.main}>
          <Outlet />
        </main>
      </div>
    </div>
  );
};
