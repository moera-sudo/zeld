// SPDX-License-Identifier: AGPL-3.0-or-later
import { DomainError } from '../../../../shared/domain/types';
import { PayrollApprovalGateway } from '../ports';

export const makeApprovePeriod =
  (gw: PayrollApprovalGateway) => async (periodId: string, password: string) => {
    if (!password) throw new DomainError('PASSWORD_REQUIRED', 'Enter the password');
    await gw.approvePeriod(periodId, password);
  };

export const makeReturnPeriod =
  (gw: PayrollApprovalGateway) => async (periodId: string, comment: string) => {
    const clean = comment.trim();
    if (clean.length < 3) {
      throw new DomainError('COMMENT_REQUIRED', 'Give the accountant a reason for returning it');
    }
    await gw.returnPeriod(periodId, clean);
  };