import { env } from '../../shared/config/env';
import { createHttpClient } from '../../shared/http/httpClient';
import {
  authApi,
  AuthGateway,
  authMock,
  makeLogin,
  useAuthStore,
} from '../../features/auth';
import {
  makeCheckLightwalletd,
  makeCompleteSetup,
  setupApi,
  SetupGateway,

  setupMock,
} from '../../features/setup';

export interface AppContainer {
  authGateway: AuthGateway;
  setupGateway: SetupGateway;
  loginUseCase: ReturnType<typeof makeLogin>;
  checkLightwalletdUseCase: ReturnType<typeof makeCheckLightwalletd>;
  completeSetupUseCase: ReturnType<typeof makeCompleteSetup>;
}

export function buildContainer(): AppContainer {
  const http = createHttpClient(() => useAuthStore.getState().accessToken);

  const authGateway = env.useMock ? authMock() : authApi(http);
  const setupGateway = env.useMock ? setupMock() : setupApi(http);

  return {
    authGateway,
    setupGateway,
    loginUseCase: makeLogin(authGateway),
    checkLightwalletdUseCase: makeCheckLightwalletd(setupGateway),
    completeSetupUseCase: makeCompleteSetup(setupGateway),
  };
}