import React, { useState } from 'react';
import { Building2, Coins, Globe, HardDriveDownload, Wallet } from 'lucide-react';
import { Banner } from '../../../../shared/ui/primitives';
import { SettingsTab } from '../../domain/settingsTypes';
import { useAdminSettings } from '../hooks/useSettings';
import { TabBackupRestore } from '../components/TabBackupRestore';
import { TabCompanyAccount } from '../components/TabCompanyAccount';
import { TabCurrencySchedule } from '../components/TabCurrencySchedule';
import { TabNetwork } from '../components/TabNetwork';
import { TabWallet } from '../components/TabWallet';

const TABS: { id: SettingsTab; label: string; icon: React.ReactNode }[] = [
  { id: 'company', label: 'Компания и аккаунт', icon: <Building2 className="h-4 w-4" /> },
  { id: 'network', label: 'Сеть и lightwalletd', icon: <Globe className="h-4 w-4" /> },
  { id: 'wallet', label: 'Кошелёк', icon: <Wallet className="h-4 w-4" /> },
  { id: 'currency', label: 'Валюта и расписание', icon: <Coins className="h-4 w-4" /> },
  { id: 'backup', label: 'Бэкап и восстановление', icon: <HardDriveDownload className="h-4 w-4" /> },
];

export const AdminSettingsPage: React.FC = () => {
  const [tab, setTab] = useState<SettingsTab>('company');
  const { data: settings, isLoading, error } = useAdminSettings();

  if (isLoading) {
    return <div className="h-48 animate-pulse rounded-2xl bg-[#111927]" />;
  }

  if (error || !settings) {
    return <Banner tone="error">Не удалось загрузить настройки сервера.</Banner>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Настройки системы</h1>
        <p className="text-sm text-gray-400">
          Конфигурация компании, узла Zcash, ключа трат и резервных копий
        </p>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-[#1f2d45] pb-3">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition ${
              tab === t.id
                ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                : 'text-gray-400 hover:bg-[#182235] hover:text-gray-200 border border-transparent'
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'company' && <TabCompanyAccount settings={settings} />}
      {tab === 'network' && <TabNetwork settings={settings} />}
      {tab === 'wallet' && <TabWallet settings={settings} />}
      {tab === 'currency' && <TabCurrencySchedule settings={settings} />}
      {tab === 'backup' && <TabBackupRestore settings={settings} />}
    </div>
  );
};