import { DomainError } from '../../../../shared/domain/types';
import { PayrollApprovalGateway } from '../ports';

export const makeApprovePeriod =
  (gw: PayrollApprovalGateway) => async (periodId: string, password: string) => {
    if (!password) throw new DomainError('PASSWORD_REQUIRED', 'Введите пароль');
    await gw.approvePeriod(periodId, password);
  };

export const makeReturnPeriod =
  (gw: PayrollApprovalGateway) => async (periodId: string, comment: string) => {
    const clean = comment.trim();
    if (clean.length < 3) {
      throw new DomainError('COMMENT_REQUIRED', 'Укажите причину возврата для бухгалтера');
    }
    await gw.returnPeriod(periodId, clean);
  };