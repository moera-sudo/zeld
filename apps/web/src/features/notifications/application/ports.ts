// SPDX-License-Identifier: AGPL-3.0-or-later
// What the notifications feature needs from the API.

export interface NotificationsState {
  // Whether Telegram is set up on the server
  configured: boolean;
}

export interface NotificationsGateway {
  getState(): Promise<NotificationsState>;
  // Sends a test message, true when Telegram accepted it
  sendTest(): Promise<boolean>;
}
