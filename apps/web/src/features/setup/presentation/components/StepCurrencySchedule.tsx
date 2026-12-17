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
        <h2 className="text-lg font-semibold text-white">4. Currency, rate and schedule</h2>
        <p className="text-sm text-gray-400">
          Rules for salary calculation and the automatic payout window.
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
            <option value="USD">USD (US dollar)</option>
            <option value="KZT">KZT (Kazakhstani tenge)</option>
            <option value="ZEC">ZEC / TAZ (directly in coin)</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <label className="block text-sm font-medium text-gray-200">Rate source</label>
          <select
            value={rateSource}
            onChange={(e) => setRateSource(e.target.value as RateSource)}
            className={selectCls}
          >
            <option value="coingecko">CoinGecko (auto quote)</option>
            <option value="manual">Manual, on payroll approval</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <label className="block text-sm font-medium text-gray-200">Company time zone</label>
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
            onChange={(e) => setPaydayRule(e.target.value as SetupDraft['paydayRule'])}
            className={selectCls}
          >
            <option value="day_25_10_00">25th of the month, 10:00</option>
            <option value="last_business_day">Last business day, 10:00</option>
          </select>
        </div>
      </div>

      <Banner tone="info">
        The fiat rate is locked when a payout is sent and permanently recorded in the payslip
        and payroll metadata.
      </Banner>

      <div className="flex justify-between pt-2">
        <Button type="button" variant="ghost" onClick={onBack} disabled={saving}>
          Back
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
          Create system and continue to backup
        </Button>
      </div>
    </div>
  );
};