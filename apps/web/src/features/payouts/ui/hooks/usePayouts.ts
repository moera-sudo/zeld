// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the payouts.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { PayoutFilter } from '../../domain/payoutTypes';

const PAYOUTS_REFRESH_MS = 15_000;

export const payoutsKeys = {
  all: ['payouts'] as const,
  list: (filter: PayoutFilter) => ['payouts', 'list', filter] as const,
};

export const usePayouts = (filter: PayoutFilter) => {
  const { payoutsGateway } = useContainer();
  return useQuery({
    queryKey: payoutsKeys.list(filter),
    queryFn: () => payoutsGateway.listPayouts(filter),
    refetchInterval: PAYOUTS_REFRESH_MS,
  });
};

// A cancellation also changes periods and bonuses, so everything is fetched again
export const useCancelPayout = () => {
  const { payoutsGateway } = useContainer();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: payoutsGateway.cancelPayout,
    onSettled: () => queryClient.invalidateQueries(),
  });
};

export const useRetryPayout = () => {
  const { payoutsGateway } = useContainer();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: payoutsGateway.retryPayout,
    onSettled: () => queryClient.invalidateQueries({ queryKey: payoutsKeys.all }),
  });
};
