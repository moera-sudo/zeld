import React, { useState } from 'react';
import { CurrencyCode, RateSource } from '../../../../shared/domain/types';
import { Banner, Button } from '../../../../shared/ui/primitives';
import { SetupDraft } from '../../domain/setupTypes';

export const StepCurrencySchedule: React.FC<{
  draft: SetupDraft;
  saving: boolean;
  onBack: () => void;
  onSaveAndContinue: (patch: Partial<SetupDraft>) => void;
}> = ({ draft, saving, onBack, onSaveAndContinue }) => {
  const [salaryCurrency, setSalaryCurrency] = useState<CurrencyCode>(draft.salaryCurrency);
  const [rateSource, setRateSource] = useState<RateSource>(draft.rateSource);
  const [timezone, setTimezone] = useState(draft.timezone);
  const [paydayRule, setPaydayRule] = useState<SetupDraft['paydayRule']>(draft.paydayRule);

  const selectCls =
    'w-full rounded-xl border border-[#25354f] bg-[#0b111c] px-3.5 py-2.5 text-sm text-white focus:border-emerald-500/70 focus:outline-none';

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-white">4. Валюта, курс и расписание</h2>
        <p className="text-sm text-gray-400">
          Правила расчёта окладов и автоматического окна выплат.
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
            <option value="USD">USD (доллар США)</option>
            <option value="KZT">KZT (казахстанский тенге)</option>
            <option value="ZEC">ZEC / TAZ (в монете напрямую)</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <label className="block text-sm font-medium text-gray-200">Источник курса</label>
          <select
            value={rateSource}
            onChange={(e) => setRateSource(e.target.value as RateSource)}
            className={selectCls}
          >
            <option value="coingecko">CoinGecko (авто-котировка)</option>
            <option value="manual">Вручную при одобрении ведомости</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <label className="block text-sm font-medium text-gray-200">Часовой пояс компании</label>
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
            onChange={(e) => setPaydayRule(e.target.value as SetupDraft['paydayRule'])}
            className={selectCls}
          >
            <option value="day_25_10_00">25 число месяца, 10:00</option>
            <option value="last_business_day">Последний рабочий день, 10:00</option>
          </select>
        </div>
      </div>

      <Banner tone="info">
        Фиатный курс фиксируется в момент отправки выплаты и навсегда записывается в расчётный лист
        и метаданные ведомости.
      </Banner>

      <div className="flex justify-between pt-2">
        <Button type="button" variant="ghost" onClick={onBack} disabled={saving}>
          Назад
        </Button>
        <Button
          type="button"
          loading={saving}
          onClick={() =>
            onSaveAndContinue({
              salaryCurrency,
              rateSource,
              timezone,
              paydayRule,
            })
          }
        >
          Создать систему и перейти к бэкапу
        </Button>
      </div>
    </div>
  );
};