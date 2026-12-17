// SPDX-License-Identifier: AGPL-3.0-or-later
// What the invitation page needs from the API. Each call returns an access token when it signs in.
import { Registration, StartedInvite } from '../domain/inviteTypes';

export interface InvitesGateway {
  // Uses the link up, so it runs only after the person presses Start
  start(token: string): Promise<StartedInvite>;
  register(registration: Registration): Promise<string>;
  resetPassword(registrationToken: string, password: string): Promise<string>;
}
