// SPDX-License-Identifier: AGPL-3.0-or-later
// Filter by one employee, used by pages that list records of many people.
import React from 'react';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { useUsers } from '../../hooks/useUsers';

export const EmployeeSelect: React.FC<{
  value: string;
  onChange: (employeeId: string) => void;
}> = ({ value, onChange }) => {
  const { data: users } = useUsers();

  return (
    <SelectField label="Employee" value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">All employees</option>
      {users?.map((user) => (
        <option key={user.id} value={user.id}>
          {user.name}
        </option>
      ))}
    </SelectField>
  );
};
