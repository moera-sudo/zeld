// SPDX-License-Identifier: AGPL-3.0-or-later
// Connects the features with the API.
import { accountApi, AccountGateway } from '../../features/account';
import {
  askToConfirmPassword,
  authApi,
  AuthGateway,
  createSession,
  Session,
  sessionStore,
  useAuthStore,
} from '../../features/auth';
import { employeeApi, EmployeeGateway } from '../../features/employee';
import { invitesApi, InvitesGateway } from '../../features/invites';
import { journalApi, JournalGateway } from '../../features/journal';
import { payoutsApi, PayoutsGateway } from '../../features/payouts';
import { payrollApi, PayrollGateway } from '../../features/payroll';
import { settingsApi, SettingsGateway } from '../../features/settings';
import { setupApi, SetupGateway } from '../../features/setup';
import { usersApi, UsersGateway } from '../../features/users';
import { createHttpClient } from '../../shared/http/httpClient';

export interface AppContainer {
  authGateway: AuthGateway;
  session: Session;
  setupGateway: SetupGateway;
  accountGateway: AccountGateway;
  settingsGateway: SettingsGateway;
  usersGateway: UsersGateway;
  invitesGateway: InvitesGateway;
  payrollGateway: PayrollGateway;
  payoutsGateway: PayoutsGateway;
  journalGateway: JournalGateway;
  employeeGateway: EmployeeGateway;
}

export function buildContainer(): AppContainer {
  const http = createHttpClient({
    getToken: () => useAuthStore.getState().accessToken,
    renewToken: () => session.renew(),
    confirmPassword: askToConfirmPassword,
  });
  const authGateway = authApi(http);
  const session = createSession(authGateway, sessionStore);

  return {
    authGateway,
    session,
    setupGateway: setupApi(http),
    accountGateway: accountApi(http),
    settingsGateway: settingsApi(http),
    usersGateway: usersApi(http),
    invitesGateway: invitesApi(http),
    payrollGateway: payrollApi(http),
    payoutsGateway: payoutsApi(http),
    journalGateway: journalApi(http),
    employeeGateway: employeeApi(http),
  };
}
