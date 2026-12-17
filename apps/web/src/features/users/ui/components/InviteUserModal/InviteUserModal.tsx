// SPDX-License-Identifier: AGPL-3.0-or-later
// Adds an employee and shows the one-time link, or only the link for an existing one.
import React, { useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { CountdownTimer } from '../../../../../shared/ui/CountdownTimer/CountdownTimer';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QrLink } from '../../../../../shared/ui/QrLink/QrLink';
import { CompanyUser, InviteLink, UserProfile } from '../../../domain/userTypes';
import { useUsersMutations } from '../../hooks/useUsers';
import { UserProfileForm } from '../UserProfileForm/UserProfileForm';
import s from './InviteUserModal.module.css';

export const InviteUserModal: React.FC<{
  user: CompanyUser | null;
  initialInvite: InviteLink | null;
  onClose: () => void;
}> = ({ user: initialUser, initialInvite, onClose }) => {
  const { createUser, createInvite } = useUsersMutations();
  const [user, setUser] = useState(initialUser);
  const [invite, setInvite] = useState(initialInvite);
  const [expiredUrl, setExpiredUrl] = useState<string | null>(null);

  const requestInvite = (userId: string) =>
    createInvite.mutate(userId, { onSuccess: setInvite });

  const handleCreate = (profile: UserProfile) => {
    // When only the link has failed, the next try must not add the same person again
    if (user) {
      requestInvite(user.id);
      return;
    }
    createUser.mutate(profile, {
      onSuccess: (created) => {
        setUser(created);
        requestInvite(created.id);
      },
    });
  };

  const isPending = createUser.isPending || createInvite.isPending;

  return (
    <Modal
      open
      onClose={onClose}
      title={invite && user ? `Invitation: ${user.name}` : 'Create employee'}
      subtitle={
        invite?.purpose === 'password_reset'
          ? 'The one-time link lets the employee set a new password.'
          : 'The one-time link lets the employee set their own login and password.'
      }
    >
      {!invite || !user ? (
        <UserProfileForm
          initial={user ?? undefined}
          submitLabel="Create invitation link"
          isSaving={isPending}
          error={createUser.error ?? createInvite.error}
          notice={
            user ? (
              <Notice tone="warning">The employee is added, but the link is not created yet.</Notice>
            ) : (
              <Notice tone="info">The employee will see only their own data.</Notice>
            )
          }
          onSubmit={handleCreate}
          onCancel={onClose}
        />
      ) : (
        <div className={s.stack}>
          <QrLink
            value={invite.url}
            label="Invitation link"
            caption={
              <div className={s.expires}>
                <span>Link expires in:</span>
                <CountdownTimer
                  expiresAtIso={invite.expiresAt}
                  onExpire={() => setExpiredUrl(invite.url)}
                />
              </div>
            }
          />
          {expiredUrl === invite.url && (
            <Notice tone="warning">The link has expired. Generate a new one.</Notice>
          )}
          {createInvite.error && <Notice tone="error">{getErrorMessage(createInvite.error)}</Notice>}
          <ModalFooter align="between">
            <Button variant="secondary" loading={isPending} onClick={() => requestInvite(user.id)}>
              {!isPending && <RefreshCw size={16} />}
              New link
            </Button>
            <Button onClick={onClose}>Done</Button>
          </ModalFooter>
        </div>
      )}
    </Modal>
  );
};
