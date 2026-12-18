// SPDX-License-Identifier: AGPL-3.0-or-later
// What the team Zcash names feature needs from the API.
import { TeamZnsBinding, ZnsRefreshResult } from '../domain/znsTypes';

export interface ZnsGateway {
  listBindings(): Promise<TeamZnsBinding[]>;
  // Asks the name registry now instead of waiting for the scheduled check
  refresh(): Promise<ZnsRefreshResult>;
}
