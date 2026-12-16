export { AdminApprovalsPage } from './ui/pages/AdminApprovalsPage';
export { makeApprovePeriod, makeReturnPeriod } from './application/usecases/approvalUseCases';
export { payrollApprovalApi } from './service/payrollApprovalApi';
export { payrollApprovalMock } from './service/mockApi';
export type { PayrollApprovalGateway } from './application/ports';
export { allocatePayrollLines } from './domain/allocate';
export type { PayrollLine, PayrollPeriod, ShortagePolicy } from './domain/allocate';