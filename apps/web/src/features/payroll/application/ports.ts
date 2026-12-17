// SPDX-License-Identifier: AGPL-3.0-or-later
// What the payroll feature needs from the API.
import {
  NewPeriod,
  PayrollPeriod,
  PeriodPreview,
  SalarySetting,
} from '../domain/payrollTypes';

export interface PayrollGateway {
  // Null when the salary of the employee is not set yet
  getSalary(employeeId: string): Promise<SalarySetting | null>;
  saveSalary(setting: SalarySetting): Promise<SalarySetting>;
  listPeriods(): Promise<PayrollPeriod[]>;
  createPeriod(period: NewPeriod): Promise<PayrollPeriod>;
  previewPeriod(periodId: string): Promise<PeriodPreview>;
  // Both need a recent password confirmation, the HTTP client asks for it
  approvePeriod(periodId: string): Promise<PeriodPreview>;
  processPeriod(periodId: string): Promise<PayrollPeriod>;
}
