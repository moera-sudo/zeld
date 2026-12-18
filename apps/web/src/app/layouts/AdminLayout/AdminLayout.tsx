// SPDX-License-Identifier: AGPL-3.0-or-later
// Full-screen workspace of a signed-in user: the navigation, the top bar and the page.
import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { LogOut, LucideIcon, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { useAuthStore, useLogout } from '../../../features/auth';
import { getErrorMessage } from '../../../shared/domain/errors';
import logo from '../../../public/logo-128.png';
import { useSidebarState } from './useSidebarState';
import s from './AdminLayout.module.css';

export interface WorkspaceLink {
  to: string;
  label: string;
  icon: LucideIcon;
  counter?: number;
}

const linkCls = ({ isActive }: { isActive: boolean }) =>
  `${s.link} ${isActive ? s.linkActive : ''}`;

// Text next to an icon, hidden when the navigation is collapsed
const NavLabel: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span className={s.label}>
    <span className={s.labelText}>{children}</span>
  </span>
);

export const AdminLayout: React.FC<{
  role: string;
  links: WorkspaceLink[];
  status?: React.ReactNode;
}> = ({ role, links, status }) => {
  const user = useAuthStore((state) => state.user);
  const logout = useLogout();
  const { isExpanded, toggle } = useSidebarState();
  // A collapsed rail shows only icons, so the names come as tooltips
  const tooltip = (text: string) => (isExpanded ? undefined : text);

  return (
    <div className={s.root}>
      <div className={`${s.sidebarSlot} ${isExpanded ? s.expanded : ''}`}>
        <aside className={s.sidebar} aria-label="Main navigation">
          <div className={s.brand}>
            <span className={s.iconBox}>
              <img src={logo} alt="" className={s.logo} />
            </span>
            <NavLabel>
              <span className={s.brandName}>Zeld</span>
            </NavLabel>
            <button
              type="button"
              onClick={toggle}
              className={`${s.link} ${s.toggle}`}
              title={isExpanded ? 'Collapse' : 'Expand'}
              aria-label={isExpanded ? 'Collapse navigation' : 'Expand navigation'}
              aria-expanded={isExpanded}
            >
              <span className={s.iconBox}>
                {isExpanded ? (
                  <PanelLeftClose className={s.icon} />
                ) : (
                  <PanelLeftOpen className={s.icon} />
                )}
              </span>
            </button>
          </div>

          <nav className={s.nav}>
            {links.map(({ to, label, icon: Icon, counter = 0 }) => (
              <NavLink key={to} to={to} className={linkCls} title={tooltip(label)} aria-label={label}>
                <span className={s.iconBox}>
                  <Icon className={s.icon} />
                  {counter > 0 && <span className={s.counter}>{counter}</span>}
                </span>
                <NavLabel>{label}</NavLabel>
              </NavLink>
            ))}
          </nav>

          <div className={s.account}>
            <div className={s.user} title={tooltip(user?.login ?? '')}>
              <span className={s.iconBox}>
                <span className={s.avatar} aria-hidden="true">
                  {user?.login.charAt(0).toUpperCase()}
                </span>
              </span>
              <NavLabel>
                <span className={s.userName}>{user?.login}</span>
                <span className={s.userRole}>{role}</span>
              </NavLabel>
            </div>
            <button
              type="button"
              onClick={() => logout.mutate()}
              disabled={logout.isPending}
              className={`${s.link} ${s.logout}`}
              title={tooltip('Sign out')}
              aria-label="Sign out"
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
          <span className={s.companyName}>{user?.companyName}</span>
          <div className={s.statusBar}>
            {logout.error && (
              <span className={s.error} role="alert">
                {getErrorMessage(logout.error)}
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
