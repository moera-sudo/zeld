// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the payouts feature.
export { PayoutsPage } from './ui/pages/PayoutsPage/PayoutsPage';
export type { PayslipSlot } from './ui/pages/PayoutsPage/PayoutsPage';
export { PayoutStatusBadge } from './ui/components/PayoutStatusBadge/PayoutStatusBadge';
export { TransferId } from './ui/components/TransferId/TransferId';
export { PAYOUT_KIND } from './domain/payoutTypes';
export type { Payout, PayoutKind, PayoutStatus } from './domain/payoutTypes';
export { payoutsKeys } from './ui/hooks/usePayouts';
export { payoutsApi } from './service/payoutsApi';
export type { PayoutsGateway } from './application/ports';
