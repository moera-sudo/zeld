// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the employee cabinet.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { PayoutAddress } from '../../domain/employeeTypes';

export const employeeKeys = {
  profile: ['employee', 'profile'] as const,
  address: ['employee', 'address'] as const,
};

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

  return {
    add: useMutation({ mutationFn: employeeGateway.addAddress, onSuccess }),
    confirm: useMutation({ mutationFn: employeeGateway.confirmAddress, onSuccess }),
  };
};
