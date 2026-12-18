// SPDX-License-Identifier: AGPL-3.0-or-later
// Zcash names (ZNS) of the team: which names point to a confirmed address and which need attention.
import { Problem } from '../../../shared/domain/problem';

export type ZnsStatus = 'pending' | 'active' | 'changed';

// The address itself is not shown to the accountant
export interface TeamZnsBinding {
  employeeId: string;
  name: string;
  status: ZnsStatus;
  checkedAt: string;
  problem: Problem | null;
}

export interface ZnsRefreshResult {
  checked: number;
  changed: number;
  failed: number;
}
