// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the employee cabinet feature.
export { EmployeeHome } from './ui/pages/EmployeeHome/EmployeeHome';
export { ProfilePage } from './ui/pages/ProfilePage/ProfilePage';
export { AddressPage } from './ui/pages/AddressPage/AddressPage';
export { MyPayoutsPage } from './ui/pages/MyPayoutsPage/MyPayoutsPage';
export { PayoutIndicator } from './ui/components/PayoutIndicator/PayoutIndicator';
export { EMPLOYEE_PATHS } from './domain/employeePaths';
export { employeeApi } from './service/employeeApi';
export type { EmployeeGateway } from './application/ports';
