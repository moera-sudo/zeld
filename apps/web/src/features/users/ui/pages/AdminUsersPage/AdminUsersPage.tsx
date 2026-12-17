// SPDX-License-Identifier: AGPL-3.0-or-later
// Employees of the company, their access, salary and payout state.
import React, { useState } from 'react';
import { Coins, KeyRound, Pencil, Power, UserPlus } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatDate } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { Table } from '../../../../../shared/ui/Table/Table';
import { CompanyUser, InviteLink, USER_STATUSES, UserStatus } from '../../../domain/userTypes';
import { EditUserModal } from '../../components/EditUserModal/EditUserModal';
import { InviteUserModal } from '../../components/InviteUserModal/InviteUserModal';
import { useUsers, useUsersMutations } from '../../hooks/useUsers';
import s from './AdminUsersPage.module.css';

const STATUS_BADGE: Record<UserStatus, { label: string; tone: BadgeTone }> = {
  invited: { label: 'Awaiting sign-in', tone: 'warning' },
  pending_verification: { label: 'Address not confirmed', tone: 'warning' },
  active: { label: 'Active', tone: 'success' },
  paused: { label: 'Payouts paused', tone: 'danger' },
};

// The salary belongs to the payroll feature, the app passes its editor in
export interface SalaryEditorProps {
  employee: { id: string; name: string };
  onClose: () => void;
}

type OpenModal =
  | { kind: 'invite'; user: CompanyUser | null; invite: InviteLink | null }
  | { kind: 'edit'; user: CompanyUser }
  | { kind: 'salary'; user: CompanyUser };

const UserRow: React.FC<{ user: CompanyUser; onOpen: (modal: OpenModal) => void }> = ({
  user,
  onOpen,
}) => {
  const { createInvite, setPaused } = useUsersMutations();
  const badge = STATUS_BADGE[user.status];
  const isPaused = user.status === 'paused';
  const error = createInvite.error ?? setPaused.error;

  return (
    <tr>
      <td className={s.name}>
        {user.name}
        {user.nickname && <span className={s.nickname}>@{user.nickname}</span>}
      </td>
      <td>{user.jobTitle ?? '—'}</td>
      <td>
        <Badge tone={badge.tone}>{badge.label}</Badge>
      </td>
      <td className={s.muted}>{formatDate(user.createdAt)}</td>
      <td>
        <div className={s.actions}>
          <Button variant="ghost" size="sm" onClick={() => onOpen({ kind: 'edit', user })}>
            <Pencil size={14} /> Edit
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onOpen({ kind: 'salary', user })}>
            <Coins size={14} /> Salary
          </Button>
          <Button
            variant="secondary"
            size="sm"
            loading={createInvite.isPending}
            onClick={() =>
              createInvite.mutate(user.id, {
                onSuccess: (invite) => onOpen({ kind: 'invite', user, invite }),
              })
            }
          >
            {!createInvite.isPending && <KeyRound size={14} />}
            {user.status === 'invited' ? 'New link' : 'Reset access'}
          </Button>
          {/* The API pauses only active employees */}
          {(isPaused || user.status === 'active') && (
            <Button
              variant={isPaused ? 'secondary' : 'danger'}
              size="sm"
              loading={setPaused.isPending}
              onClick={() => setPaused.mutate({ userId: user.id, isPaused: !isPaused })}
            >
              {!setPaused.isPending && <Power size={14} />}
              {isPaused ? 'Resume' : 'Pause'}
            </Button>
          )}
        </div>
        {error && (
          <p className={s.error} role="alert">
            {getErrorMessage(error)}
          </p>
        )}
      </td>
    </tr>
  );
};

export const AdminUsersPage: React.FC<{
  salaryEditor: React.ComponentType<SalaryEditorProps>;
}> = ({ salaryEditor: SalaryEditor }) => {
  const [status, setStatus] = useState<UserStatus | ''>('');
  const users = useUsers(status || undefined);
  const [modal, setModal] = useState<OpenModal | null>(null);
  const close = () => setModal(null);

  return (
    <>
      <PageHeader
        title="Users and access"
        description="Manage the company's employees"
        actions={
          <Button onClick={() => setModal({ kind: 'invite', user: null, invite: null })}>
            <UserPlus size={18} />
            Create employee
          </Button>
        }
      />

      <div className={s.filters}>
        <SelectField
          label="Status"
          value={status}
          onChange={(e) => setStatus(e.target.value as UserStatus | '')}
        >
          <option value="">All statuses</option>
          {USER_STATUSES.map((value) => (
            <option key={value} value={value}>
              {STATUS_BADGE[value].label}
            </option>
          ))}
        </SelectField>
      </div>

      <QueryState query={users} errorTitle="The user list is not updated">
        {(list) => (
          <Card flush>
            {list.length === 0 ? (
              <p className={s.empty}>
                {status
                  ? 'No employees with this status.'
                  : 'No employees yet. Click “Create employee” to send an invitation.'}
              </p>
            ) : (
              <Table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Job title</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th className={s.right}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {list.map((user) => (
                    <UserRow key={user.id} user={user} onOpen={setModal} />
                  ))}
                </tbody>
              </Table>
            )}
          </Card>
        )}
      </QueryState>

      {modal?.kind === 'invite' && (
        <InviteUserModal user={modal.user} initialInvite={modal.invite} onClose={close} />
      )}
      {modal?.kind === 'edit' && <EditUserModal user={modal.user} onClose={close} />}
      {modal?.kind === 'salary' && <SalaryEditor employee={modal.user} onClose={close} />}
    </>
  );
};
