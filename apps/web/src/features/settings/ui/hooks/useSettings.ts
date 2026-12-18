// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the company settings and the network connection.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FieldValues, UseFormReturn } from 'react-hook-form';
import { useContainer } from '../../../../app/di/ContainerContext';
import { setCompanyName } from '../../../auth';
import { CompanySettings, SettingsChanges } from '../../domain/settingsTypes';

export const settingsKeys = {
  company: ['settings', 'company'] as const,
  connection: ['settings', 'connection'] as const,
};
const CONNECTION_REFRESH_MS = 10_000;

export const useCompanySettings = () => {
  const { settingsGateway } = useContainer();
  return useQuery({ queryKey: settingsKeys.company, queryFn: settingsGateway.getSettings });
};

export const useUpdateSettings = () => {
  const { settingsGateway } = useContainer();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: settingsGateway.updateSettings,
    onSuccess: (settings) => {
      queryClient.setQueryData(settingsKeys.company, settings);
      setCompanyName(settings.companyName);
    },
  });
};

export const useNetworkConnection = () => {
  const { settingsGateway } = useContainer();
  return useQuery({
    queryKey: settingsKeys.connection,
    queryFn: settingsGateway.getConnection,
    refetchInterval: CONNECTION_REFRESH_MS,
  });
};

// Sends only the changed fields of a settings tab
export function useSaveSettingsForm<T extends SettingsChanges & FieldValues>(
  form: UseFormReturn<T>,
  toForm: (settings: CompanySettings) => T,
) {
  const update = useUpdateSettings();
  const save = (values: T) => {
    const saved = form.formState.defaultValues as Partial<T>;
    const changed = Object.entries(values).filter(([field, value]) => value !== saved[field]);
    update.mutate(Object.fromEntries(changed), {
      onSuccess: (settings) => form.reset(toForm(settings)),
    });
  };
  return { update, save };
}
