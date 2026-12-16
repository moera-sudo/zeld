// src/features/users/presentation/pages/AdminUsersPage.tsx
import React, { useState } from 'react';
import { KeyRound, Power, UserPlus } from 'lucide-react';
import { Badge, Banner, Button, Card } from '../../../../shared/ui/primitives';
import { StaffInviteLink, StaffStatus } from '../../domain/userTypes';
import { InviteAccountantModal } from '../components/InviteAccountantModal';
import { useAccountants, useUsersMutations } from '../hooks/useUsers';

const STATUS_BADGE: Record<StaffStatus, { label: string; tone: 'emerald' | 'amber' | 'rose' }> = {
  active: { label: 'Активен', tone: 'emerald' },
  invited: { label: 'Ожидает входа', tone: 'amber' },
  disabled: { label: 'Отключён', tone: 'rose' },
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

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Пользователи и доступ</h1>
          <p className="text-sm text-gray-400">
            Управление учётными записями бухгалтеров компании
          </p>
        </div>
        <Button
          onClick={() => {
            setActiveInvite(null);
            setModalOpen(true);
          }}
        >
          <UserPlus className="h-4 w-4" />
          Создать бухгалтера
        </Button>
      </div>

      {error && <Banner tone="error">Не удалось загрузить список пользователей.</Banner>}

      <Card className="overflow-hidden p-0">
        {isLoading ? (
          <div className="h-40 animate-pulse bg-[#111927]" />
        ) : !users || users.length === 0 ? (
          <div className="p-10 text-center text-sm text-gray-400">
            Бухгалтеры ещё не созданы. Нажмите «Создать бухгалтера», чтобы отправить приглашение.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#1f2d45] bg-[#0e1522] text-xs uppercase text-gray-400">
                <tr>
                  <th className="px-5 py-3.5">Имя</th>
                  <th className="px-5 py-3.5">Логин</th>
                  <th className="px-5 py-3.5">Роль</th>
                  <th className="px-5 py-3.5">Статус</th>
                  <th className="px-5 py-3.5">Создан</th>
                  <th className="px-5 py-3.5 text-right">Действия</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f2d45]">
                {users.map((u) => {
                  const st = STATUS_BADGE[u.status];
                  return (
                    <tr key={u.id} className="hover:bg-[#151f30]">
                      <td className="px-5 py-4 font-medium text-white">{u.name}</td>
                      <td className="px-5 py-4 font-mono text-xs text-gray-300">
                        {u.login ?? '—'}
                      </td>
                      <td className="px-5 py-4 text-gray-300">Бухгалтер</td>
                      <td className="px-5 py-4">
                        <Badge tone={st.tone}>{st.label}</Badge>
                      </td>
                      <td className="px-5 py-4 text-xs text-gray-400">
                        {new Date(u.createdAt).toLocaleDateString('ru-RU')}
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex justify-end gap-2">
                          <Button
                            variant="secondary"
                            className="px-2.5 py-1.5 text-xs"
                            onClick={() => handleReset(u.id)}
                          >
                            <KeyRound className="h-3.5 w-3.5" />
                            Сбросить доступ
                          </Button>
                          <Button
                            variant={u.status === 'disabled' ? 'secondary' : 'danger'}
                            className="px-2.5 py-1.5 text-xs"
                            onClick={() =>
                              setDisabled.mutate({
                                userId: u.id,
                                disabled: u.status !== 'disabled',
                              })
                            }
                          >
                            <Power className="h-3.5 w-3.5" />
                            {u.status === 'disabled' ? 'Включить' : 'Отключить'}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <InviteAccountantModal
        open={modalOpen}
        initialInvite={activeInvite}
        onClose={() => setModalOpen(false)}
      />
    </div>
  );
};