// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ContainerProvider } from '../di/ContainerContext';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

export const AppProviders: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <QueryClientProvider client={queryClient}>
    <ContainerProvider>{children}</ContainerProvider>
  </QueryClientProvider>
);