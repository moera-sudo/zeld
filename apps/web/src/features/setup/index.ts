// SPDX-License-Identifier: AGPL-3.0-or-later
export { SetupPage } from './ui/pages/SetupPage/SetupPage';
export { makeCheckLightwalletd, makeCompleteSetup } from './application/usecases/setupUseCases';
export { setupApi } from './service/setupApi';
export { setupMock } from './service/mockApi';
export type { SetupGateway } from './application/ports';