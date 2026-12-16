import React, { useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { Check, Copy, RefreshCw } from 'lucide-react';
import { Modal } from '../../../../shared/ui/Modal';
import { Banner, Button, Input } from '../../../../shared/ui/primitives';
import { CountdownTimer } from '../../../../shared/ui/ZcashWidgets';
import { StaffInviteLink } from '../../domain/userTypes';
import { useUsersMutations } from '../hooks/useUsers';

export const InviteAccountantModal: React.FC<{
  open: boolean;
  initialInvite?: StaffInviteLink | null;
  onClose: () => void;
}> = ({ open, initialInvite = null, onClose }) => {
  const { createInvite, resetAccess } = useUsersMutations();
  const [name, setName] = useState('');
  const [invite, setInvite] = useState<StaffInviteLink | null>(initialInvite);
  const [expired, setExpired] = useState(false);
  const [copied, setCopied] = useState(false);

  // Синхронизируем при открытии для "Сброса доступа"
  React.useEffect(() => {
    if (open) {
      setInvite(initialInvite);
      setExpired(false);
      setName('');
    }
  }, [open, initialInvite]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    const res = await createInvite.mutateAsync(name.trim());
    setInvite(res);
    setExpired(false);
  };

  const handleRegenerate = async () => {
    if (!invite) return;
    const res = await resetAccess.mutateAsync(invite.userId);
    setInvite(res);
    setExpired(false);
  };

  const handleCopy = async () => {
    if (!invite) return;
    await navigator.clipboard.writeText(invite.inviteUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={invite ? `Приглашение: ${invite.name}` : 'Создать бухгалтера'}
      subtitle="Одноразовая ссылка действует 5 минут. Бухгалтер сам задаст логин и пароль."
    >
      {!invite ? (
        <form onSubmit={handleCreate} className="space-y-4">
          <Input
            label="Имя бухгалтера"
            placeholder="Например: Айгуль Серикова"
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoFocus
          />
          <Banner tone="info">
            Бухгалтер сможет готовить ведомости и приглашать сотрудников, но не получит доступ к
            ключу трат (в режиме разделения обязанностей).
          </Banner>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={onClose}>
              Отмена
            </Button>
            <Button type="submit" disabled={!name.trim()} loading={createInvite.isPending}>
              Создать ссылку-приглашение
            </Button>
          </div>
        </form>
      ) : (
        <div className="space-y-4">
          <div className="flex flex-col items-center gap-3 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-5">
            <div className="rounded-xl bg-white p-3">
              <QRCodeSVG value={invite.inviteUrl} size={156} />
            </div>
            <div className="flex items-center gap-2 text-xs text-gray-400">
              <span>Ссылка сгорит через:</span>
              <CountdownTimer
                expiresAtIso={invite.expiresAt}
                onExpire={() => setExpired(true)}
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <input
              readOnly
              value={invite.inviteUrl}
              className="flex-1 rounded-xl border border-[#25354f] bg-[#0b111c] px-3 py-2 font-mono text-xs text-gray-200"
            />
            <Button type="button" variant="secondary" onClick={handleCopy}>
              {copied ? <Check className="h-4 w-4 text-emerald-400" /> : <Copy className="h-4 w-4" />}
              {copied ? 'Скопировано' : 'Копировать'}
            </Button>
          </div>

          {expired && (
            <Banner tone="warning">Срок действия ссылки истёк. Сгенерируйте новую.</Banner>
          )}

          <div className="flex justify-between pt-2">
            <Button
              type="button"
              variant="secondary"
              loading={resetAccess.isPending}
              onClick={handleRegenerate}
            >
              <RefreshCw className="h-4 w-4" />
              Новая ссылка
            </Button>
            <Button type="button" onClick={onClose}>
              Готово
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
};