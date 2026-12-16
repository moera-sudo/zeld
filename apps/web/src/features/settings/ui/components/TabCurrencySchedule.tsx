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
          <h3 className="text-base font-semibold text-white">Валюта, курс и расписание</h3>
          <p className="text-xs text-gray-400">
            Курс фиксируется в момент отправки выплаты и пишется в расчётный лист.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Валюта окладов</label>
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
            <label className="block text-sm font-medium text-gray-200">Источник курса</label>
            <select
              value={rateSource}
              onChange={(e) => setRateSource(e.target.value as RateSource)}
              className={selectCls}
            >
              <option value="coingecko">CoinGecko</option>
              <option value="manual">Вручную</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Часовой пояс</label>
            <select
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              className={selectCls}
            >
              <option value="Asia/Almaty">UTC+5 (Астана / Алматы)</option>
              <option value="UTC">UTC+0</option>
              <option value="Europe/Moscow">UTC+3</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">День выплаты</label>
            <select
              value={paydayRule}
              onChange={(e) => setPaydayRule(e.target.value as AdminSettings['paydayRule'])}
              className={selectCls}
            >
              <option value="day_25_10_00">25 число, 10:00</option>
              <option value="last_business_day">Последний рабочий день, 10:00</option>
            </select>
          </div>
        </div>

        {saved && <Banner tone="success">Расписание и параметры курса обновлены.</Banner>}

        <div className="flex justify-end">
          <Button type="submit" loading={updateSchedule.isPending}>
            Сохранить расписание
          </Button>
        </div>
      </form>
    </Card>
  );
};