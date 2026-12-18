// SPDX-License-Identifier: AGPL-3.0-or-later
// Notification endpoints of the Zeld API.
import { HttpClient } from '../../../shared/http/httpClient';
import { NotificationsGateway } from '../application/ports';

export const notificationsApi = (http: HttpClient): NotificationsGateway => ({
  getState: () => http.get<{ configured: boolean }>('/notifications'),

  sendTest: async () =>
    (await http.post<{ configured: boolean; delivered: boolean }>('/notifications/test')).delivered,
});
