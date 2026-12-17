// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { KeyRound, Power, UserPlus } from 'lucide-react';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { Skeleton } from '../../../../../shared/ui/Skeleton/Skeleton';
import { Table } from '../../../../../shared/ui/Table/Table';
import { StaffInviteLink, StaffStatus } from '../../../domain/userTypes';
import { InviteAccountantModal } from '../../components/InviteAccountantModal/InviteAccountantModal';
import { useAccountants, useUsersMutations } from '../../hooks/useUsers';
import s from './AdminUsersPage.module.css';

const STATUS_BADGE: Record<StaffStatus, { label: string; tone: BadgeTone }> = {
  active: { label: 'Active', tone: 'success' },
  invited: { label: 'Awaiting sign-in', tone: 'warning' },
  disabled: { label: 'Disabled', tone: 'danger' },
};

export const AdminUsersPage: React.FC = () => {
  const { data: users, isLoading, error } = useAccountants();
  const { resetAccess, setDisabled } = useUsersMutations();

  const [modalOpen, setModalOpen] = useState(false);
  const [activeInvite, setActiveInvite] = useState<StaffInviteLink | null>(null);

  const handleReset = async (userId: string) => {
    const link = await resetAccess.mutateAsync(userId);
    setActiveInvite(link);
    setModalOpen(true);
  };

  const openCreate = () => {
    setActiveInvite(null);
    setModalOpen(true);
  };

  const renderBody = () => {
    if (isLoading) return <Skeleton height={160} />;
    if (!users || users.length === 0) {
      return (
        <p className={s.empty}>
          No accountants yet. Click “Create accountant” to send an invitation.
        </p>
      );
    }
    return (
      <Table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Login</th>
            <th>Role</th>
            <th>Status</th>
            <th>Created</th>
            <th className={s.right}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => {
            const st = STATUS_BADGE[u.status];
            const isDisabled = u.status === 'disabled';
            return (
              <tr key={u.id}>
                <td className={s.name}>{u.name}</td>
                <td className={s.mono}>{u.login ?? '—'}</td>
                <td>Accountant</td>
                <td>
                  <Badge tone={st.tone}>{st.label}</Badge>
                </td>
                <td className={s.muted}>{new Date(u.createdAt).toLocaleDateString('en-US')}</td>
                <td>
                  <div className={s.actions}>
                    <Button variant="secondary" size="sm" onClick={() => handleReset(u.id)}>
                      <KeyRound size={14} />
                      Reset access
                    </Button>
                    <Button
                      variant={isDisabled ? 'secondary' : 'danger'}
                      size="sm"
                      onClick={() => setDisabled.mutate({ userId: u.id, disabled: !isDisabled })}
                    >
                      <Power size={14} />
                      {isDisabled ? 'Enable' : 'Disable'}
                    </Button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </Table>
    );
  };

  return (
    <>
      <PageHeader
        title="Users and access"
        description="Manage the company's accountant accounts"
        actions={
          <Button onClick={openCreate}>
            <UserPlus size={18} />
            Create accountant
          </Button>
        }
      />

      {error && <Notice tone="error">Failed to load the user list.</Notice>}

      <Card flush>{renderBody()}</Card>

      <InviteAccountantModal
        open={modalOpen}
        initialInvite={activeInvite}
        onClose={() => setModalOpen(false)}
      />
    </>
  );
};
