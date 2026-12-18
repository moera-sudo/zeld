// SPDX-License-Identifier: AGPL-3.0-or-later
// State of a payout in plain words, the same for the accountant and the employee.
import React from 'react';
import { Badge } from '../../../../../shared/ui/Badge/Badge';
import { PayoutStatus } from '../../../domain/payoutTypes';
import { PAYOUT_STATUS } from './payoutStatusLook';

export const PayoutStatusBadge: React.FC<{ status: PayoutStatus }> = ({ status }) => (
  <Badge tone={PAYOUT_STATUS[status].tone}>{PAYOUT_STATUS[status].label}</Badge>
);
