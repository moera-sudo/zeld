// SPDX-License-Identifier: AGPL-3.0-or-later
// Day of month when payouts start.
import React from 'react';
import { SelectField, SelectFieldProps } from '../../../../../shared/ui/SelectField/SelectField';
import { MAX_PAYOUT_DAY } from '../../../domain/settingsTypes';

const DAYS = Array.from({ length: MAX_PAYOUT_DAY }, (_, index) => index + 1);

export const PayoutDaySelect = React.forwardRef<
  HTMLSelectElement,
  Omit<SelectFieldProps, 'label' | 'children'>
>((props, ref) => (
  <SelectField ref={ref} label="Payout day" hint="Payouts start on this day of every month" {...props}>
    {DAYS.map((day) => (
      <option key={day} value={day}>
        {day}
      </option>
    ))}
  </SelectField>
));
PayoutDaySelect.displayName = 'PayoutDaySelect';
