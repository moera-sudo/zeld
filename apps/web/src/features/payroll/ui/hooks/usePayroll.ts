// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the salary settings and the payroll periods.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { accountKeys } from '../../../account';
import { payoutsKeys } from '../../../payouts';
import { isPeriodMoving } from '../../domain/payrollTypes';

const MOVING_REFRESH_MS = 15_000;

export const payrollKeys = {
  salary: (employeeId: string) => ['payroll', 'salary', employeeId] as const,
  periods: ['payroll', 'periods'] as const,
  preview: (periodId: string) => ['payroll', 'periods', periodId, 'preview'] as const,
};

export const useSalarySetting = (employeeId: string) => {
  const { payrollGateway } = useContainer();
  return useQuery({
    queryKey: payrollKeys.salary(employeeId),
    queryFn: () => payrollGateway.getSalary(employeeId),
  });
};

export const useSaveSalary = () => {
  const { payrollGateway } = useContainer();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: payrollGateway.saveSalary,
    onSuccess: (saved) => queryClient.setQueryData(payrollKeys.salary(saved.employeeId), saved),
  });
};

export const usePayrollPeriods = () => {
  const { payrollGateway } = useContainer();
  return useQuery({
    queryKey: payrollKeys.periods,
    queryFn: payrollGateway.listPeriods,
    refetchInterval: (query) =>
      query.state.data?.some(isPeriodMoving) ? MOVING_REFRESH_MS : false,
  });
};

export const usePeriodPreview = (periodId: string, isEnabled: boolean) => {
  const { payrollGateway } = useContainer();
  return useQuery({
    queryKey: payrollKeys.preview(periodId),
    queryFn: () => payrollGateway.previewPeriod(periodId),
    enabled: isEnabled,
  });
};

export const usePeriodActions = () => {
  const { payrollGateway } = useContainer();
  const queryClient = useQueryClient();
  // A period changes the balance and the payouts too
  const onSettled = () =>
    Promise.all(
      [payrollKeys.periods, payoutsKeys.all, accountKeys.all].map((queryKey) =>
        queryClient.invalidateQueries({ queryKey }),
      ),
    );

  return {
    create: useMutation({ mutationFn: payrollGateway.createPeriod, onSettled }),
    approve: useMutation({
      mutationFn: payrollGateway.approvePeriod,
      onSuccess: (preview) =>
        queryClient.setQueryData(payrollKeys.preview(preview.period.id), preview),
      onSettled,
    }),
    process: useMutation({ mutationFn: payrollGateway.processPeriod, onSettled }),
  };
};
