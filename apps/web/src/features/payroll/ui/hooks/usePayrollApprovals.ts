// SPDX-License-Identifier: AGPL-3.0-or-later
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const usePayrollApprovals = () => {
  const { payrollApprovalGateway } = useContainer();
  return useQuery({
    queryKey: ['admin-approvals'],
    queryFn: () => payrollApprovalGateway.listForApproval(),
  });
};

export const useApprovalActions = () => {
  const { approvePeriodUseCase, returnPeriodUseCase } = useContainer();
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ['admin-approvals'] });

  return {
    approve: useMutation({
      mutationFn: ({ id, password }: { id: string; password: string }) =>
        approvePeriodUseCase(id, password),
      onSuccess: refresh,
    }),
    returnToAccountant: useMutation({
      mutationFn: ({ id, comment }: { id: string; comment: string }) =>
        returnPeriodUseCase(id, comment),
      onSuccess: refresh,
    }),
  };
};