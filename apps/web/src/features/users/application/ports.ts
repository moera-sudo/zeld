// SPDX-License-Identifier: AGPL-3.0-or-later
// What the users feature needs from the API.
import { CompanyUser, Dismissal, InviteLink, UserProfile, UserStatus } from '../domain/userTypes';

export interface UsersGateway {
  listUsers(status?: UserStatus): Promise<CompanyUser[]>;
  createUser(profile: UserProfile): Promise<CompanyUser>;
  updateUser(userId: string, profile: UserProfile): Promise<CompanyUser>;
  // Registration for a new user, a new password for a registered one
  createInvite(userId: string): Promise<InviteLink>;
  setPaused(userId: string, isPaused: boolean): Promise<void>;
  // Signs the employee out and cancels payouts that have not left
  dismissUser(userId: string): Promise<Dismissal>;
  restoreUser(userId: string): Promise<void>;
}
