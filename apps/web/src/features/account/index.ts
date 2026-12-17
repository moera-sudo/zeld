// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the company account feature.
export { AccountPage } from './ui/pages/AccountPage/AccountPage';
export { WalletIndicator } from './ui/components/WalletIndicator/WalletIndicator';
export { accountKeys } from './ui/hooks/useAccount';
export { accountApi } from './service/accountApi';
export type { AccountGateway } from './application/ports';
