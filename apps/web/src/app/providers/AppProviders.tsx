// SPDX-License-Identifier: AGPL-3.0-or-later
// Providers of the whole app and the cache of server data.
import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PasswordDialog, useAuthStore } from '../../features/auth';
import { setupKeys } from '../../features/setup';
import { DomainError } from '../../shared/domain/types';
import { ContainerProvider } from '../di/ContainerProvider';

const isRefusal = (error: unknown) =>
  error instanceof DomainError && error.status !== undefined && error.status < 500;

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // A refused request gives the same answer again
      retry: (failures, error) => failures < 1 && !isRefusal(error),
      refetchOnWindowFocus: false,
    },
  },
});

// **Important: the next user must not see the data of the previous one
useAuthStore.subscribe((state, previous) => {
  if (state.user?.id === previous.user?.id) return;
  queryClient.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== setupKeys.status[0] });
});

export const AppProviders: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <QueryClientProvider client={queryClient}>
    <ContainerProvider>
      {children}
      <PasswordDialog />
    </ContainerProvider>
  </QueryClientProvider>
);
