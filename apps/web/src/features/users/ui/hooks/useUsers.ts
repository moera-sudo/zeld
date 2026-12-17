// SPDX-License-Identifier: AGPL-3.0-or-later
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const useAccountants = () => {
  const { usersGateway } = useContainer();
  return useQuery({
    queryKey: ['admin-users'],
    queryFn: () => usersGateway.listAccountants(),
  });
};

export const useUsersMutations = () => {
  const { usersGateway } = useContainer();
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ['admin-users'] });

  return {
    createInvite: useMutation({
      mutationFn: (name: string) => usersGateway.createAccountantInvite(name),
      onSuccess: refresh,
    }),
    resetAccess: useMutation({
      mutationFn: (userId: string) => usersGateway.resetAccess(userId),
      onSuccess: refresh,
    }),
    setDisabled: useMutation({
      mutationFn: ({ userId, disabled }: { userId: string; disabled: boolean }) =>
        usersGateway.setDisabled(userId, disabled),
      onSuccess: refresh,
    }),
  };
};