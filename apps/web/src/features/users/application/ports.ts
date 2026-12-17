// SPDX-License-Identifier: AGPL-3.0-or-later
import { AccountantUser, StaffInviteLink } from '../domain/userTypes';

export interface UsersGateway {
  listAccountants(): Promise<AccountantUser[]>;
  createAccountantInvite(name: string): Promise<StaffInviteLink>;
  resetAccess(userId: string): Promise<StaffInviteLink>;
  setDisabled(userId: string, disabled: boolean): Promise<void>;
}