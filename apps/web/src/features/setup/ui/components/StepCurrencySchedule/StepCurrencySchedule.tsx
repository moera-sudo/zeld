// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 4: salary currency, rate source, time zone and payday.
import React, { useState } from 'react';
import { CurrencyCode, RateSource } from '../../../../../shared/domain/types';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { SetupDraft } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepCurrencySchedule.module.css';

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

  return (
    <StepLayout
      step={4}
      total={SETUP_TOTAL_STEPS}
      title="Currency, rate and schedule"
      onBack={onBack}
      backDisabled={saving}
      primary={{
        label: 'Create system',
        loading: saving,
        onClick: () => onSaveAndContinue({ salaryCurrency, rateSource, timezone, paydayRule }),
      }}
    >
      <div className={s.grid}>
        <SelectField
          label="Salary currency"
          value={salaryCurrency}
          onChange={(e) => setSalaryCurrency(e.target.value as CurrencyCode)}
        >
          <option value="USD">USD (US dollar)</option>
          <option value="KZT">KZT (Kazakhstani tenge)</option>
          <option value="ZEC">ZEC / TAZ (directly in coin)</option>
        </SelectField>

        <SelectField
          label="Rate source"
          value={rateSource}
          onChange={(e) => setRateSource(e.target.value as RateSource)}
        >
          <option value="coingecko">CoinGecko (auto quote)</option>
          <option value="manual">Manual, on payroll approval</option>
        </SelectField>

        <SelectField
          label="Company time zone"
          value={timezone}
          onChange={(e) => setTimezone(e.target.value)}
        >
          <option value="Asia/Almaty">UTC+5 (Astana / Almaty)</option>
          <option value="UTC">UTC+0</option>
          <option value="Europe/Moscow">UTC+3</option>
        </SelectField>

        <SelectField
          label="Payday"
          value={paydayRule}
          onChange={(e) => setPaydayRule(e.target.value as SetupDraft['paydayRule'])}
        >
          <option value="day_25_10_00">25th of the month, 10:00</option>
          <option value="last_business_day">Last business day, 10:00</option>
        </SelectField>
      </div>

      <Notice tone="info">
        The fiat rate is locked when a payout is sent and permanently recorded in the payslip and
        payroll metadata.
      </Notice>
    </StepLayout>
  );
};
