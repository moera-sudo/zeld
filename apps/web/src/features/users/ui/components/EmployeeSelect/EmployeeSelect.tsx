// SPDX-License-Identifier: AGPL-3.0-or-later
// Choice of one employee: a filter of a list or a field of a form.
import React from 'react';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { isDismissed } from '../../../domain/userTypes';
import { useUsers } from '../../hooks/useUsers';

export const EmployeeSelect: React.FC<{
  value: string;
  onChange: (employeeId: string) => void;
  // The empty choice, e.g. "All employees" for a filter
  emptyLabel?: string;
  error?: string;
  // Forms leave out the archive, filters keep it for the history
  hideDismissed?: boolean;
}> = ({ value, onChange, emptyLabel = 'All employees', error, hideDismissed = false }) => {
  const { data } = useUsers();
  const users = hideDismissed ? data?.filter((user) => !isDismissed(user)) : data;

  return (
    <SelectField
      label="Employee"
      value={value}
      error={error}
      onChange={(e) => onChange(e.target.value)}
    >
      <option value="">{emptyLabel}</option>
      {users?.map((user) => (
        <option key={user.id} value={user.id}>
          {user.name}
        </option>
      ))}
    </SelectField>
  );
};
