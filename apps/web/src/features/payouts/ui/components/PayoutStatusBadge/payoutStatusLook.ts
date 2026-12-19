// SPDX-License-Identifier: AGPL-3.0-or-later
// Plain names and colors of payout states.
import { BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { PayoutStatus } from '../../../domain/payoutTypes';

export const PAYOUT_STATUS: Record<PayoutStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Waiting', tone: 'neutral' },
  sending: { label: 'Sending', tone: 'warning' },
  unknown: { label: 'Being checked', tone: 'warning' },
  sent: { label: 'Sent', tone: 'info' },
  confirmed: { label: 'Confirmed', tone: 'success' },
  failed: { label: 'Failed', tone: 'danger' },
  cancelled: { label: 'Cancelled', tone: 'neutral' },
};
