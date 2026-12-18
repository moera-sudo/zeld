// SPDX-License-Identifier: AGPL-3.0-or-later
// Current step of the wizard, asked from the server.
import { useQuery } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const setupKeys = { status: ['setup', 'status'] as const };

export const useSetupStatus = () => {
  const { setupGateway } = useContainer();
  return useQuery({ queryKey: setupKeys.status, queryFn: setupGateway.getStatus });
};
