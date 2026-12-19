// SPDX-License-Identifier: AGPL-3.0-or-later
// Employees of the company, their access, salary and payout state.
import React, { useState } from 'react';
import { Archive, ArchiveRestore, Coins, KeyRound, Pencil, Power, UserPlus } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { formatDate } from '../../../../../shared/lib/format';
import { Badge, BadgeTone } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { SelectField } from '../../../../../shared/ui/SelectField/SelectField';
import { TableCard } from '../../../../../shared/ui/TableCard/TableCard';
import {
  CompanyUser,
  InviteLink,
  isDismissed,
  USER_STATUSES,
  UserStatus,
} from '../../../domain/userTypes';
import { DismissUserModal } from '../../components/DismissUserModal/DismissUserModal';
import { EditUserModal } from '../../components/EditUserModal/EditUserModal';
import { InviteUserModal } from '../../components/InviteUserModal/InviteUserModal';
import { useUsers, useUsersMutations } from '../../hooks/useUsers';
import s from './AdminUsersPage.module.css';

const STATUS_BADGE: Record<UserStatus, { label: string; tone: BadgeTone }> = {
  invited: { label: 'Awaiting sign-in', tone: 'warning' },
  pending_verification: { label: 'Address not confirmed', tone: 'warning' },
  active: { label: 'Active', tone: 'success' },
  paused: { label: 'Payouts paused', tone: 'danger' },
  dismissed: { label: 'Dismissed', tone: 'neutral' },
};

// The salary belongs to the payroll feature, the app passes its editor in
export interface SalaryEditorProps {
  employee: { id: string; name: string };
  onClose: () => void;
}

type OpenModal =
  | { kind: 'invite'; user: CompanyUser | null; invite: InviteLink | null }
  | { kind: 'edit'; user: CompanyUser }
  | { kind: 'salary'; user: CompanyUser }
  | { kind: 'dismiss'; user: CompanyUser };

const UserRow: React.FC<{ user: CompanyUser; onOpen: (modal: OpenModal) => void }> = ({
  user,
  onOpen,
}) => {
  const { createInvite, setPaused, restoreUser } = useUsersMutations();
  const badge = STATUS_BADGE[user.status];
  const isPaused = user.status === 'paused';
  const error = createInvite.error ?? setPaused.error ?? restoreUser.error;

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
      <td data-muted>{formatDate(user.createdAt)}</td>
      <td>
        {isDismissed(user) ? (
          <div className={s.actions}>
            <Button
              variant="secondary"
              size="sm"
              loading={restoreUser.isPending}
              onClick={() => restoreUser.mutate(user.id)}
            >
              {!restoreUser.isPending && <ArchiveRestore size={14} />}
              Restore
            </Button>
          </div>
        ) : (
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
            <Button variant="ghost" size="sm" onClick={() => onOpen({ kind: 'dismiss', user })}>
              <Archive size={14} /> Dismiss
            </Button>
          </div>
        )}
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
  // More about the team from other features, e.g. their Zcash names
  footer?: React.ReactNode;
}> = ({ salaryEditor: SalaryEditor, footer }) => {
  const [status, setStatus] = useState<UserStatus | ''>('');
  const users = useUsers(status || undefined);
  // Without a filter the archive stays hidden, it has its own choice in the list
  const visible = (list: CompanyUser[]) =>
    status ? list : list.filter((user) => !isDismissed(user));
  const [modal, setModal] = useState<OpenModal | null>(null);
  const close = () => setModal(null);

  return (
    <>
      <PageHeader
        title="Employees"
        actions={
          <Button onClick={() => setModal({ kind: 'invite', user: null, invite: null })}>
            <UserPlus size={18} />
            Add employee
          </Button>
        }
      />

      <div className={s.filters}>
        <SelectField
          label="Status"
          value={status}
          onChange={(e) => setStatus(e.target.value as UserStatus | '')}
        >
          <option value="">Current team</option>
          {USER_STATUSES.map((value) => (
            <option key={value} value={value}>
              {value === 'dismissed' ? 'Archive' : STATUS_BADGE[value].label}
            </option>
          ))}
        </SelectField>
      </div>

      <QueryState query={users} errorTitle="The user list is not updated">
        {(all) => {
          const list = visible(all);
          return (
            <TableCard
              isEmpty={list.length === 0}
              empty={status ? 'No employees with this status' : 'No employees yet'}
            >
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Job title</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th data-right>Actions</th>
                </tr>
              </thead>
              <tbody>
                {list.map((user) => (
                  <UserRow key={user.id} user={user} onOpen={setModal} />
                ))}
              </tbody>
            </TableCard>
          );
        }}
      </QueryState>
      {footer}

      {modal?.kind === 'invite' && (
        <InviteUserModal user={modal.user} initialInvite={modal.invite} onClose={close} />
      )}
      {modal?.kind === 'edit' && <EditUserModal user={modal.user} onClose={close} />}
      {modal?.kind === 'salary' && <SalaryEditor employee={modal.user} onClose={close} />}
      {modal?.kind === 'dismiss' && <DismissUserModal user={modal.user} onClose={close} />}
    </>
  );
};
