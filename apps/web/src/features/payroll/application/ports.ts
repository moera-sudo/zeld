import { PayrollPeriod } from '../domain/allocate';

export interface PayrollApprovalGateway {
  listForApproval(): Promise<PayrollPeriod[]>;
  approvePeriod(periodId: string, password: string): Promise<void>;
  returnPeriod(periodId: string, comment: string): Promise<void>;
}