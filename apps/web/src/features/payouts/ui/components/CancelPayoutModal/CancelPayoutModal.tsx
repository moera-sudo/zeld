// SPDX-License-Identifier: AGPL-3.0-or-later
// Asks before a payout that has not left is cancelled for good.
import React from 'react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatFiat } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { Payout, PAYOUT_KIND } from '../../../domain/payoutTypes';
import { useCancelPayout } from '../../hooks/usePayouts';

export const CancelPayoutModal: React.FC<{
  payout: Payout;
  employeeName: string;
  onClose: () => void;
}> = ({ payout, employeeName, onClose }) => {
  const cancel = useCancelPayout();

  return (
    <Modal open onClose={onClose} title="Cancel this payout?" size="md">
      <p>
        {PAYOUT_KIND[payout.kind]} of {formatFiat(payout.fiatAmount, payout.currency)} for{' '}
        {employeeName} will never be sent. The other payouts of the queue go on without it.
      </p>
      <Notice tone="warning">
        {payout.kind === 'salary'
          ? 'This salary cannot be paid again in the same period. Pay it as a bonus if it is still needed.'
          : 'The bonus is cancelled together with its payout.'}
      </Notice>
      {cancel.error && <Notice tone="error">{getErrorMessage(cancel.error)}</Notice>}
      <ModalFooter>
        <Button variant="secondary" onClick={onClose}>
          Keep it
        </Button>
        <Button
          variant="danger"
          loading={cancel.isPending}
          onClick={() => cancel.mutate(payout.id, { onSuccess: onClose })}
        >
          Cancel payout
        </Button>
      </ModalFooter>
    </Modal>
  );
};
