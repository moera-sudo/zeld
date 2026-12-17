// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Building2, Coins, Globe, HardDriveDownload, Wallet } from 'lucide-react';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { Skeleton } from '../../../../../shared/ui/Skeleton/Skeleton';
import { SettingsTab } from '../../../domain/settingsTypes';
import { useAdminSettings } from '../../hooks/useSettings';
import { TabBackupRestore } from '../../components/TabBackupRestore/TabBackupRestore';
import { TabCompanyAccount } from '../../components/TabCompanyAccount/TabCompanyAccount';
import { TabCurrencySchedule } from '../../components/TabCurrencySchedule/TabCurrencySchedule';
import { TabNetwork } from '../../components/TabNetwork/TabNetwork';
import { TabWallet } from '../../components/TabWallet/TabWallet';
import s from './AdminSettingsPage.module.css';

const TABS: { id: SettingsTab; label: string; icon: React.ReactNode }[] = [
  { id: 'company', label: 'Company and account', icon: <Building2 size={16} /> },
  { id: 'network', label: 'Network and lightwalletd', icon: <Globe size={16} /> },
  { id: 'wallet', label: 'Wallet', icon: <Wallet size={16} /> },
  { id: 'currency', label: 'Currency and schedule', icon: <Coins size={16} /> },
  { id: 'backup', label: 'Backup and restore', icon: <HardDriveDownload size={16} /> },
];

export const AdminSettingsPage: React.FC = () => {
  const [tab, setTab] = useState<SettingsTab>('company');
  const { data: settings, isLoading, error } = useAdminSettings();

  if (isLoading) return <Skeleton />;

  if (error || !settings) {
    return <Notice tone="error">Failed to load server settings.</Notice>;
  }

  return (
    <>
      <PageHeader
        title="System settings"
        description="Company, Zcash node, spending key and backup configuration"
      />

      <div className={s.tabs} role="tablist" aria-label="Settings sections">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`${s.tab} ${tab === t.id ? s.tabActive : ''}`}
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
    </>
  );
};
