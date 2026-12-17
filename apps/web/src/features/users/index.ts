// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the users feature.
export { AdminUsersPage } from './ui/pages/AdminUsersPage/AdminUsersPage';
export type { SalaryEditorProps } from './ui/pages/AdminUsersPage/AdminUsersPage';
export { EmployeeSelect } from './ui/components/EmployeeSelect/EmployeeSelect';
export { useEmployeeNames } from './ui/hooks/useUsers';
export { usersApi } from './service/usersApi';
export type { UsersGateway } from './application/ports';
