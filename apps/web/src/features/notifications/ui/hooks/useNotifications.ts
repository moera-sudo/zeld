// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the Telegram notifications.
import { useMutation, useQuery } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const useNotificationsState = () => {
  const { notificationsGateway } = useContainer();
  return useQuery({
    queryKey: ['notifications'],
    queryFn: notificationsGateway.getState,
  });
};

export const useTestNotification = () => {
  const { notificationsGateway } = useContainer();
  return useMutation({ mutationFn: notificationsGateway.sendTest });
};
