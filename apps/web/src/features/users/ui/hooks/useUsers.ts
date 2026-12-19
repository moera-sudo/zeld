// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the users.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { UserProfile, UserStatus } from '../../domain/userTypes';

export const usersKeys = {
  all: ['users'] as const,
  list: (status?: UserStatus) => ['users', 'list', status ?? 'all'] as const,
};

export const useUsers = (status?: UserStatus) => {
  const { usersGateway } = useContainer();
  return useQuery({
    queryKey: usersKeys.list(status),
    queryFn: () => usersGateway.listUsers(status),
  });
};

export const useUsersMutations = () => {
  const { usersGateway } = useContainer();
  const queryClient = useQueryClient();
  const onSettled = () => queryClient.invalidateQueries({ queryKey: usersKeys.all });

  return {
    createUser: useMutation({ mutationFn: usersGateway.createUser, onSettled }),
    updateUser: useMutation({
      mutationFn: ({ userId, profile }: { userId: string; profile: UserProfile }) =>
        usersGateway.updateUser(userId, profile),
      onSettled,
    }),
    // gcTime: the link works like a password and is shown only once
    createInvite: useMutation({ mutationFn: usersGateway.createInvite, gcTime: 0 }),
    setPaused: useMutation({
      mutationFn: ({ userId, isPaused }: { userId: string; isPaused: boolean }) =>
        usersGateway.setPaused(userId, isPaused),
      onSettled,
    }),
    // Payouts, periods and bonuses change too, so everything is fetched again
    dismissUser: useMutation({
      mutationFn: usersGateway.dismissUser,
      onSettled: () => queryClient.invalidateQueries(),
    }),
    restoreUser: useMutation({ mutationFn: usersGateway.restoreUser, onSettled }),
  };
};

// Names by id for pages that get only employee ids from the API
export const useEmployeeNames = (): Map<string, string> => {
  const { data: users } = useUsers();
  return new Map(users?.map((user) => [user.id, user.name]));
};
