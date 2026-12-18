// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the payroll feature.
export { AdminApprovalsPage } from './ui/pages/AdminApprovalsPage/AdminApprovalsPage';
export { SalarySettingsModal } from './ui/components/SalarySettingsModal/SalarySettingsModal';
export { usePayrollPeriods } from './ui/hooks/usePayroll';
export { payrollApi } from './service/payrollApi';
export type { PayrollGateway } from './application/ports';
