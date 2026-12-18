// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the company wallet.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

const ACCOUNT_REFRESH_MS = 10_000;

export const accountKeys = {
  all: ['account'] as const,
  balance: ['account', 'balance'] as const,
  address: ['account', 'address'] as const,
};

export const useCompanyAccount = () => {
  const { accountGateway } = useContainer();
  return useQuery({
    queryKey: accountKeys.balance,
    queryFn: accountGateway.getAccount,
    refetchInterval: ACCOUNT_REFRESH_MS,
  });
};

export const useTopUpAddress = () => {
  const { accountGateway } = useContainer();
  return useQuery({ queryKey: accountKeys.address, queryFn: accountGateway.getAddress });
};

export const usePaymentLink = () => {
  const { accountGateway } = useContainer();
  return useMutation({ mutationFn: accountGateway.createPaymentLink });
};

// Lock and unlock change the balance answer, so it is asked again
export const useWalletLock = () => {
  const { accountGateway } = useContainer();
  const queryClient = useQueryClient();
  const refresh = () => queryClient.invalidateQueries({ queryKey: accountKeys.balance });

  const unlock = (walletPassword: string) => accountGateway.unlock(walletPassword).finally(refresh);
  const lock = useMutation({ mutationFn: accountGateway.lock, onSettled: refresh });
  return { unlock, lock };
};
