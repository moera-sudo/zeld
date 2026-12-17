// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { CurrencyCode, RateSource } from '../../../../../shared/domain/types';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { AdminSettings } from '../../../domain/settingsTypes';
import { useSettingsMutations } from '../../hooks/useSettings';
import s from './TabCurrencySchedule.module.css';

export const TabCurrencySchedule: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { updateSchedule } = useSettingsMutations();

  const [salaryCurrency, setSalaryCurrency] = useState<CurrencyCode>(settings.salaryCurrency);
  const [rateSource, setRateSource] = useState<RateSource>(settings.rateSource);
  const [timezone, setTimezone] = useState(settings.timezone);
  const [paydayRule, setPaydayRule] = useState(settings.paydayRule);
  const [saved, setSaved] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    await updateSchedule.mutateAsync({ salaryCurrency, rateSource, timezone, paydayRule });
    setSaved(true);
  };

  return (
    <Card
      title="Currency, rate and schedule"
      description="The rate is locked when a payout is sent and recorded in the payslip."
    >
      <form onSubmit={handleSave} className={s.form}>
        <div className={s.grid}>
          <SelectField
            label="Salary currency"
            value={salaryCurrency}
            onChange={(e) => setSalaryCurrency(e.target.value as CurrencyCode)}
          >
            <option value="USD">USD</option>
            <option value="KZT">KZT</option>
            <option value="ZEC">ZEC / TAZ</option>
          </SelectField>

          <SelectField
            label="Rate source"
            value={rateSource}
            onChange={(e) => setRateSource(e.target.value as RateSource)}
          >
            <option value="coingecko">CoinGecko</option>
            <option value="manual">Manual</option>
          </SelectField>

          <SelectField label="Time zone" value={timezone} onChange={(e) => setTimezone(e.target.value)}>
            <option value="Asia/Almaty">UTC+5 (Astana / Almaty)</option>
            <option value="UTC">UTC+0</option>
            <option value="Europe/Moscow">UTC+3</option>
          </SelectField>

          <SelectField
            label="Payday"
            value={paydayRule}
            onChange={(e) => setPaydayRule(e.target.value as AdminSettings['paydayRule'])}
          >
            <option value="day_25_10_00">25th of the month, 10:00</option>
            <option value="last_business_day">Last business day, 10:00</option>
          </SelectField>
        </div>

        {saved && <Notice tone="success">Schedule and rate settings updated.</Notice>}

        <div className={s.footer}>
          <Button type="submit" loading={updateSchedule.isPending}>
            Save schedule
          </Button>
        </div>
      </form>
    </Card>
  );
};
