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

// A tab that another feature adds, e.g. notifications
export interface ExtraSettingsTab {
  id: string;
  label: string;
  icon: React.ReactNode;
  content: React.ReactNode;
}

const TABS: { id: string; label: string; icon: React.ReactNode }[] = [
  { id: 'company', label: 'Company', icon: <Building2 size={16} /> },
  { id: 'network', label: 'Network', icon: <Globe size={16} /> },
  { id: 'currency', label: 'Schedule', icon: <Coins size={16} /> },
];

export const AdminSettingsPage: React.FC<{ extraTabs?: ExtraSettingsTab[] }> = ({
  extraTabs = [],
}) => {
  const [tab, setTab] = useState('company');
  const settings = useCompanySettings();
  const extraTab = extraTabs.find((item) => item.id === tab);

  return (
    <>
      <PageHeader title="Settings" />

      <div className={s.tabs} role="tablist" aria-label="Settings sections">
        {[...TABS, ...extraTabs].map((item) => (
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

      {extraTab ? (
        extraTab.content
      ) : tab === 'network' ? (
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
