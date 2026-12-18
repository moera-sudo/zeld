// SPDX-License-Identifier: AGPL-3.0-or-later
// Choice of one employee: a filter of a list or a field of a form.
import React from 'react';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { useUsers } from '../../hooks/useUsers';

export const EmployeeSelect: React.FC<{
  value: string;
  onChange: (employeeId: string) => void;
  // The empty choice, e.g. "All employees" for a filter
  emptyLabel?: string;
  error?: string;
}> = ({ value, onChange, emptyLabel = 'All employees', error }) => {
  const { data: users } = useUsers();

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
