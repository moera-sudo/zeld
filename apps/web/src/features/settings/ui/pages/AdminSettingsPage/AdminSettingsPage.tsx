// SPDX-License-Identifier: AGPL-3.0-or-later
// Company settings of the accountant, split into tabs.
import React, { useState } from 'react';
import { Building2, Coins, Globe } from 'lucide-react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { TabCompanyAccount } from '../../components/TabCompanyAccount/TabCompanyAccount';
import { TabCurrencySchedule } from '../../components/TabCurrencySchedule/TabCurrencySchedule';
import { TabNetwork } from '../../components/TabNetwork/TabNetwork';
import { useCompanySettings } from '../../hooks/useSettings';
import s from './AdminSettingsPage.module.css';

type SettingsTab = 'company' | 'network' | 'currency';

const TABS: { id: SettingsTab; label: string; icon: React.ReactNode }[] = [
  { id: 'company', label: 'Company and account', icon: <Building2 size={16} /> },
  { id: 'network', label: 'Network and lightwalletd', icon: <Globe size={16} /> },
  { id: 'currency', label: 'Currency and schedule', icon: <Coins size={16} /> },
];

export const AdminSettingsPage: React.FC = () => {
  const [tab, setTab] = useState<SettingsTab>('company');
  const settings = useCompanySettings();

  return (
    <>
      <PageHeader title="System settings" description="Company, Zcash network and payout schedule" />

      <div className={s.tabs} role="tablist" aria-label="Settings sections">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            onClick={() => setTab(item.id)}
            className={`${s.tab} ${tab === item.id ? s.tabActive : ''}`}
          >
            {item.icon}
            {item.label}
          </button>
        ))}
      </div>

      {tab === 'network' ? (
        <TabNetwork />
      ) : (
        <QueryState query={settings} errorTitle="Settings are not loaded">
          {(data) =>
            tab === 'company' ? (
              <TabCompanyAccount settings={data} />
            ) : (
              <TabCurrencySchedule settings={data} />
            )
          }
        </QueryState>
      )}
    </>
  );
};
