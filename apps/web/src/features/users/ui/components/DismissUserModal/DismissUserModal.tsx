// SPDX-License-Identifier: AGPL-3.0-or-later
// Asks before an employee goes to the archive, then tells what happened to their payouts.
import React from 'react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { CompanyUser, Dismissal } from '../../../domain/userTypes';
import { useUsersMutations } from '../../hooks/useUsers';

const DismissalResult: React.FC<{ result: Dismissal; onClose: () => void }> = ({
  result,
  onClose,
}) => (
  <>
    <Notice tone="success">
      {result.cancelledPayouts > 0
        ? `${result.cancelledPayouts} payouts that had not left are cancelled.`
        : 'There were no payouts to cancel.'}
    </Notice>
    {result.payoutsInFlight > 0 && (
      <Notice tone="info">
        {result.payoutsInFlight} payouts were already on their way, they arrive as usual.
      </Notice>
    )}
    <ModalFooter>
      <Button onClick={onClose}>Done</Button>
    </ModalFooter>
  </>
);

export const DismissUserModal: React.FC<{
  user: CompanyUser;
  onClose: () => void;
}> = ({ user, onClose }) => {
  const { dismissUser } = useUsersMutations();

  return (
    <Modal open onClose={onClose} title={`Dismiss ${user.name}?`} size="md">
      {dismissUser.data ? (
        <DismissalResult result={dismissUser.data} onClose={onClose} />
      ) : (
        <>
          <p>The employee goes to the archive:</p>
          <ul>
            <li>they are signed out and cannot sign in;</li>
            <li>payouts and bonuses that have not left are cancelled;</li>
            <li>they are left out of new pay periods.</li>
          </ul>
          <p>
            Payouts already on their way still arrive. Payslips, income statements and the journal
            stay, issued statements can still be verified. You can restore the employee later.
          </p>
          {dismissUser.error && <Notice tone="error">{getErrorMessage(dismissUser.error)}</Notice>}
          <ModalFooter>
            <Button variant="secondary" onClick={onClose}>
              Keep
            </Button>
            <Button
              variant="danger"
              loading={dismissUser.isPending}
              onClick={() => dismissUser.mutate(user.id)}
            >
              Dismiss
            </Button>
          </ModalFooter>
        </>
      )}
    </Modal>
  );
};
