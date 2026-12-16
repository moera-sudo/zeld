import React, { useState } from 'react';
import { getPasswordStrength } from '../../../../shared/domain/security';
import { Banner, Button, Card, Input } from '../../../../shared/ui/primitives';
import { AdminSettings } from '../../domain/settingsTypes';
import { useSettingsMutations } from '../hooks/useSettings';

export const TabCompanyAccount: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { updateCompany, changePassword } = useSettingsMutations();

  const [companyName, setCompanyName] = useState(settings.companyName);
  const [adminName, setAdminName] = useState(settings.adminName);
  const [profileSaved, setProfileSaved] = useState(false);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passMsg, setPassMsg] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  const strength = getPasswordStrength(newPassword);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileSaved(false);
    await updateCompany.mutateAsync({ companyName, adminName });
    setProfileSaved(true);
  };

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setPassMsg(null);
    if (newPassword.length < 10) {
      setPassMsg({ tone: 'error', text: 'Новый пароль должен содержать минимум 10 символов' });
      return;
    }
    if (newPassword !== confirmPassword) {
      setPassMsg({ tone: 'error', text: 'Пароли не совпадают' });
      return;
    }
    try {
      await changePassword.mutateAsync({ currentPassword, newPassword });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setPassMsg({
        tone: 'success',
        text: 'Пароль обновлён, ключ трат перешифрован на сервере.',
      });
    } catch (err) {
      setPassMsg({
        tone: 'error',
        text: err instanceof Error ? err.message : 'Ошибка смены пароля',
      });
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <form onSubmit={saveProfile} className="space-y-4">
          <h3 className="text-base font-semibold text-white">Профиль компании и администратора</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Название компании"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
            />
            <Input
              label="Имя администратора"
              value={adminName}
              onChange={(e) => setAdminName(e.target.value)}
            />
          </div>
          <Input label="Логин" value={settings.adminLogin} disabled hint="Логин изменить нельзя" />

          {profileSaved && <Banner tone="success">Данные компании сохранены.</Banner>}
          <div className="flex justify-end">
            <Button type="submit" loading={updateCompany.isPending}>
              Сохранить изменения
            </Button>
          </div>
        </form>
      </Card>

      <Card>
        <form onSubmit={handlePasswordSubmit} className="space-y-4">
          <div>
            <h3 className="text-base font-semibold text-white">Смена мастер-пароля</h3>
            <p className="text-xs text-gray-400">
              Этим паролем шифруется ключ трат (Argon2id + XChaCha20-Poly1305). При смене пароля
              ключ перешифровывается автоматически.
            </p>
          </div>

          {passMsg && <Banner tone={passMsg.tone}>{passMsg.text}</Banner>}

          <Input
            label="Текущий пароль"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Новый пароль"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              hint={newPassword ? `Надёжность: ${strength.label}` : undefined}
            />
            <Input
              label="Подтверждение нового пароля"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>

          <div className="flex justify-end">
            <Button type="submit" variant="secondary" loading={changePassword.isPending}>
              Обновить пароль и перешифровать ключ
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};