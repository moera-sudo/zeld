// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the setup feature.
export { SetupPage } from './ui/pages/SetupPage/SetupPage';
export { SetupNotice } from './ui/components/SetupNotice/SetupNotice';
export { setupKeys, useSetupStatus } from './ui/hooks/useSetupStatus';
export { setupApi } from './service/setupApi';
export type { SetupGateway } from './application/ports';
