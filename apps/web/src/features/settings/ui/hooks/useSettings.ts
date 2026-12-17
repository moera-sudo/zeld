// SPDX-License-Identifier: AGPL-3.0-or-later
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const useAdminSettings = () => {
  const { settingsGateway } = useContainer();
  return useQuery({
    queryKey: ['admin-settings'],
    queryFn: () => settingsGateway.getSettings(),
  });
};

export const useSettingsMutations = () => {
  const { settingsGateway } = useContainer();
  const qc = useQueryClient();

  const invalidate = () => qc.invalidateQueries({ queryKey: ['admin-settings'] });

  return {
    updateCompany: useMutation({
      mutationFn: settingsGateway.updateCompanyProfile,
      onSuccess: invalidate,
    }),
    changePassword: useMutation({
      mutationFn: settingsGateway.changePassword,
    }),
    updateNetwork: useMutation({
      mutationFn: settingsGateway.updateNetwork,
      onSuccess: invalidate,
    }),
    rotateWallet: useMutation({
      mutationFn: settingsGateway.rotateWallet,
      onSuccess: invalidate,
    }),
    updateSchedule: useMutation({
      mutationFn: settingsGateway.updateCurrencySchedule,
      onSuccess: invalidate,
    }),
  };
};