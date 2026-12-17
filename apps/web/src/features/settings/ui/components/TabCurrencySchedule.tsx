import React, { useState } from 'react';
import { CurrencyCode, RateSource } from '../../../../shared/domain/types';
import { Banner, Button, Card } from '../../../../shared/ui/primitives';
import { AdminSettings } from '../../domain/settingsTypes';
import { useSettingsMutations } from '../hooks/useSettings';

export const TabCurrencySchedule: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { updateSchedule } = useSettingsMutations();

  const [salaryCurrency, setSalaryCurrency] = useState<CurrencyCode>(settings.salaryCurrency);
  const [rateSource, setRateSource] = useState<RateSource>(settings.rateSource);
  const [timezone, setTimezone] = useState(settings.timezone);
  const [paydayRule, setPaydayRule] = useState(settings.paydayRule);
  const [saved, setSaved] = useState(false);

  const selectCls =
    'w-full rounded-xl border border-[#25354f] bg-[#0b111c] px-3.5 py-2.5 text-sm text-white focus:border-emerald-500/70 focus:outline-none';

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    await updateSchedule.mutateAsync({ salaryCurrency, rateSource, timezone, paydayRule });
    setSaved(true);
  };

  return (
    <Card>
      <form onSubmit={handleSave} className="space-y-5">
        <div>
          <h3 className="text-base font-semibold text-white">Currency, rate and schedule</h3>
          <p className="text-xs text-gray-400">
            The rate is locked when a payout is sent and recorded in the payslip.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Salary currency</label>
            <select
              value={salaryCurrency}
              onChange={(e) => setSalaryCurrency(e.target.value as CurrencyCode)}
              className={selectCls}
            >
              <option value="USD">USD</option>
              <option value="KZT">KZT</option>
              <option value="ZEC">ZEC / TAZ</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Rate source</label>
            <select
              value={rateSource}
              onChange={(e) => setRateSource(e.target.value as RateSource)}
              className={selectCls}
            >
              <option value="coingecko">CoinGecko</option>
              <option value="manual">Manual</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Time zone</label>
            <select
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              className={selectCls}
            >
              <option value="Asia/Almaty">UTC+5 (Astana / Almaty)</option>
              <option value="UTC">UTC+0</option>
              <option value="Europe/Moscow">UTC+3</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Payday</label>
            <select
              value={paydayRule}
              onChange={(e) => setPaydayRule(e.target.value as AdminSettings['paydayRule'])}
              className={selectCls}
            >
              <option value="day_25_10_00">25th of the month, 10:00</option>
              <option value="last_business_day">Last business day, 10:00</option>
            </select>
          </div>
        </div>

        {saved && <Banner tone="success">Schedule and rate settings updated.</Banner>}

        <div className="flex justify-end">
          <Button type="submit" loading={updateSchedule.isPending}>
            Save schedule
          </Button>
        </div>
      </form>
    </Card>
  );
};