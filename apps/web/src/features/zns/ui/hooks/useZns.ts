// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the team Zcash names.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const znsKeys = { bindings: ['zns', 'bindings'] as const };

export const useZnsBindings = () => {
  const { znsGateway } = useContainer();
  return useQuery({ queryKey: znsKeys.bindings, queryFn: znsGateway.listBindings });
};

export const useZnsRefresh = () => {
  const { znsGateway } = useContainer();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: znsGateway.refresh,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: znsKeys.bindings }),
  });
};
