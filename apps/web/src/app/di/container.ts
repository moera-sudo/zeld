// SPDX-License-Identifier: AGPL-3.0-or-later
import { env } from '../../shared/config/env';
import { createHttpClient } from '../../shared/http/httpClient';
import { authApi, AuthGateway, authMock, makeLogin, useAuthStore } from '../../features/auth';
import {
  makeCheckLightwalletd,
  makeCompleteSetup,
  setupApi,
  SetupGateway,
  setupMock,
} from '../../features/setup';
import { settingsApi, SettingsGateway, settingsMock } from '../../features/settings';
import { usersApi, UsersGateway, usersMock } from '../../features/users';
import {
  makeApprovePeriod,
  makeReturnPeriod,
  payrollApprovalApi,
  PayrollApprovalGateway,
  payrollApprovalMock,
} from '../../features/payroll';

export interface AppContainer {
  authGateway: AuthGateway;
  setupGateway: SetupGateway;
  settingsGateway: SettingsGateway;
  usersGateway: UsersGateway;
  payrollApprovalGateway: PayrollApprovalGateway;
  loginUseCase: ReturnType<typeof makeLogin>;
  checkLightwalletdUseCase: ReturnType<typeof makeCheckLightwalletd>;
  completeSetupUseCase: ReturnType<typeof makeCompleteSetup>;
  approvePeriodUseCase: ReturnType<typeof makeApprovePeriod>;
  returnPeriodUseCase: ReturnType<typeof makeReturnPeriod>;
}

export function buildContainer(): AppContainer {
  const http = createHttpClient(() => useAuthStore.getState().accessToken);

  const authGateway = env.useMock ? authMock() : authApi(http);
  const setupGateway = env.useMock ? setupMock() : setupApi(http);
  const settingsGateway = env.useMock ? settingsMock() : settingsApi(http);
  const usersGateway = env.useMock ? usersMock() : usersApi(http);
  const payrollApprovalGateway = env.useMock
    ? payrollApprovalMock()
    : payrollApprovalApi(http);

  return {
    authGateway,
    setupGateway,
    settingsGateway,
    usersGateway,
    payrollApprovalGateway,
    loginUseCase: makeLogin(authGateway),
    checkLightwalletdUseCase: makeCheckLightwalletd(setupGateway),
    completeSetupUseCase: makeCompleteSetup(setupGateway),
    approvePeriodUseCase: makeApprovePeriod(payrollApprovalGateway),
    returnPeriodUseCase: makeReturnPeriod(payrollApprovalGateway),
  };
}