import React from 'react';
import { Outlet } from 'react-router-dom';
import { Badge } from '../../shared/ui/primitives';
import { env } from '../../shared/config/env';

export const PublicLayout: React.FC = () => (
  <div className="flex min-h-screen flex-col bg-[#090e17] text-gray-100">
    <header className="border-b border-[#1f2d45] bg-[#0c121e]/80 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4">
        <div className="flex items-center gap-2.5">
          <span className="text-base font-bold tracking-tight text-white">ZELD</span>
          <span className="text-xs text-gray-500">Private Payroll</span>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="amber">TESTNET</Badge>
          {env.useMock && <Badge tone="blue">MOCK API</Badge>}
        </div>
      </div>
    </header>

    <main className="flex flex-1 items-center justify-center px-4 py-10">
      <Outlet />
    </main>
  </div>
);