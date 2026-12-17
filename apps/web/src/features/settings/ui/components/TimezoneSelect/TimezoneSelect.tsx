// SPDX-License-Identifier: AGPL-3.0-or-later
// Select with every time zone, the same list in the wizard and in the settings.
import React, { useMemo } from 'react';
import { SelectField, SelectFieldProps } from '../../../../../shared/ui/SelectField/SelectField';
import { listTimezones } from '../../../domain/settingsTypes';

export const TimezoneSelect = React.forwardRef<
  HTMLSelectElement,
  Omit<SelectFieldProps, 'label' | 'children'> & { current: string }
>(({ current, ...props }, ref) => {
  const timezones = useMemo(() => listTimezones(current), [current]);
  return (
    <SelectField ref={ref} label="Company time zone" {...props}>
      {timezones.map((timezone) => (
        <option key={timezone} value={timezone}>
          {timezone.replaceAll('_', ' ')}
        </option>
      ))}
    </SelectField>
  );
});
TimezoneSelect.displayName = 'TimezoneSelect';
