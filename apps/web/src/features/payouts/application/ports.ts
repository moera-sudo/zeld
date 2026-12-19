// SPDX-License-Identifier: AGPL-3.0-or-later
// What the payouts feature needs from the API.
import { Payout, PayoutFilter } from '../domain/payoutTypes';

export interface PayoutsGateway {
  listPayouts(filter: PayoutFilter): Promise<Payout[]>;
  // A refusal of the wallet is not an error: the payout comes back with its error code
  retryPayout(payoutId: string): Promise<Payout>;
  // Only a payout that has not left, it is never sent afterwards
  cancelPayout(payoutId: string): Promise<Payout>;
}
