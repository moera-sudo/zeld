// SPDX-License-Identifier: AGPL-3.0-or-later
import { PayrollPeriod } from '../domain/allocate';

export interface PayrollApprovalGateway {
  listForApproval(): Promise<PayrollPeriod[]>;
  approvePeriod(periodId: string, password: string): Promise<void>;
  returnPeriod(periodId: string, comment: string): Promise<void>;
}