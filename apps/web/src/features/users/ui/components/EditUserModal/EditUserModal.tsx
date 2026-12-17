// SPDX-License-Identifier: AGPL-3.0-or-later
// Changes the name, nickname or job title of an employee.
import React from 'react';
import { Modal } from '../../../../../shared/ui/Modal/Modal';
import { CompanyUser } from '../../../domain/userTypes';
import { useUsersMutations } from '../../hooks/useUsers';
import { UserProfileForm } from '../UserProfileForm/UserProfileForm';

export const EditUserModal: React.FC<{ user: CompanyUser; onClose: () => void }> = ({
  user,
  onClose,
}) => {
  const { updateUser } = useUsersMutations();

  return (
    <Modal open onClose={onClose} title={`Edit: ${user.name}`} size="md">
      <UserProfileForm
        initial={user}
        submitLabel="Save"
        isSaving={updateUser.isPending}
        error={updateUser.error}
        onSubmit={(profile) =>
          updateUser.mutate({ userId: user.id, profile }, { onSuccess: onClose })
        }
        onCancel={onClose}
      />
    </Modal>
  );
};
