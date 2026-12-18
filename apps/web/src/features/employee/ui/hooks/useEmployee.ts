// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the employee cabinet.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { PayoutAddress } from '../../domain/employeeTypes';

export const employeeKeys = {
  profile: ['employee', 'profile'] as const,
  address: ['employee', 'address'] as const,
  payouts: ['employee', 'payouts'] as const,
  zns: ['employee', 'zns'] as const,
};

const PAYOUTS_REFRESH_MS = 30_000;

export const useEmployeeProfile = () => {
  const { employeeGateway } = useContainer();
  return useQuery({ queryKey: employeeKeys.profile, queryFn: employeeGateway.getProfile });
};

export const usePayoutAddress = () => {
  const { employeeGateway } = useContainer();
  return useQuery({ queryKey: employeeKeys.address, queryFn: employeeGateway.getAddress });
};

export const useAddressActions = () => {
  const { employeeGateway } = useContainer();
  const queryClient = useQueryClient();
  // A new or confirmed address changes the employee status too
  const onSuccess = (address: PayoutAddress) => {
    queryClient.setQueryData(employeeKeys.address, address);
    return queryClient.invalidateQueries({ queryKey: employeeKeys.profile });
  };

  // A wrong code uses up an attempt, so the count is asked again
  const onError = () => queryClient.invalidateQueries({ queryKey: employeeKeys.address });

  return {
    add: useMutation({ mutationFn: employeeGateway.addAddress, onSuccess }),
    confirm: useMutation({ mutationFn: employeeGateway.confirmAddress, onSuccess, onError }),
  };
};

export const useMyPayouts = () => {
  const { employeeGateway } = useContainer();
  return useQuery({
    queryKey: employeeKeys.payouts,
    queryFn: employeeGateway.listPayouts,
    refetchInterval: PAYOUTS_REFRESH_MS,
  });
};

export const useZnsBinding = () => {
  const { employeeGateway } = useContainer();
  return useQuery({ queryKey: employeeKeys.zns, queryFn: employeeGateway.getZns });
};

// A name changes the address check and the employee status, so all three are asked again
export const useZnsActions = () => {
  const { employeeGateway } = useContainer();
  const queryClient = useQueryClient();
  const onSuccess = () =>
    Promise.all(
      [employeeKeys.zns, employeeKeys.address, employeeKeys.profile].map((queryKey) =>
        queryClient.invalidateQueries({ queryKey }),
      ),
    );

  return {
    link: useMutation({ mutationFn: employeeGateway.linkZns, onSuccess }),
    reverify: useMutation({ mutationFn: employeeGateway.reverifyZns, onSuccess }),
    unlink: useMutation({ mutationFn: employeeGateway.unlinkZns, onSuccess }),
  };
};
