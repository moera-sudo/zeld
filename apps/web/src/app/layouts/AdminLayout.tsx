import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { CheckSquare, LogOut, Settings, ShieldCheck, Users } from 'lucide-react';
import { useAuthStore, useLogout } from '../../features/auth';
import { usePayrollApprovals } from '../../features/payroll/ui/hooks/usePayrollApprovals';
import { Badge } from '../../shared/ui/primitives';

export const AdminLayout: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const logout = useLogout();
  const { data: periods } = usePayrollApprovals();

  const pendingCount =
    periods?.filter((p) => p.status === 'pending_approval').length ?? 0;

  const linkCls = ({ isActive }: { isActive: boolean }) =>
    `flex items-center justify-between rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
      isActive
        ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
        : 'text-gray-400 hover:bg-[#182235] hover:text-white border border-transparent'
    }`;

  return (
    <div className="flex min-h-screen bg-[#090e17] text-gray-100">
      {/* Боковое меню */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-[#1f2d45] bg-[#0c121e] p-4 md:flex">
        <div className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 text-emerald-400">
            <ShieldCheck className="h-4 w-4" />
          </div>
          <div>
            <div className="text-sm font-bold text-white">ZELD</div>
            <div className="text-[11px] text-gray-500">Администратор</div>
          </div>
        </div>

        <nav className="flex-1 space-y-1.5">
          <NavLink to="/admin/settings" className={linkCls}>
            <span className="flex items-center gap-2.5">
              <Settings className="h-4 w-4" /> Настройки
            </span>
          </NavLink>
          <NavLink to="/admin/users" className={linkCls}>
            <span className="flex items-center gap-2.5">
              <Users className="h-4 w-4" /> Пользователи
            </span>
          </NavLink>
          <NavLink to="/admin/approvals" className={linkCls}>
            <span className="flex items-center gap-2.5">
              <CheckSquare className="h-4 w-4" /> Одобрения
            </span>
            {pendingCount > 0 && <Badge tone="amber">{pendingCount}</Badge>}
          </NavLink>
        </nav>

        <div className="border-t border-[#1f2d45] pt-3">
          <div className="mb-2 px-2 text-xs text-gray-400 truncate">
            {user?.name} ({user?.login})
          </div>
          <button
            type="button"
            onClick={logout}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm text-gray-400 hover:bg-[#182235] hover:text-rose-300"
          >
            <LogOut className="h-4 w-4" /> Выйти
          </button>
        </div>
      </aside>

      {/* Основной контент */}
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-[#1f2d45] bg-[#0c121e]/80 px-6 backdrop-blur">
          <div className="flex items-center gap-3">
            <span className="font-semibold text-white">{user?.companyName}</span>
            <Badge tone="amber">TESTNET</Badge>
          </div>

          <div className="flex items-center gap-3 text-xs text-gray-400">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              lightwalletd отвечает • #3 185 110
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-5xl flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};