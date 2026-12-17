// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { getPasswordStrength } from '../../../../../shared/domain/security';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { AdminSettings } from '../../../domain/settingsTypes';
import { useSettingsMutations } from '../../hooks/useSettings';
import s from './TabCompanyAccount.module.css';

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
      setPassMsg({ tone: 'error', text: 'The new password must be at least 10 characters' });
      return;
    }
    if (newPassword !== confirmPassword) {
      setPassMsg({ tone: 'error', text: 'Passwords do not match' });
      return;
    }
    try {
      await changePassword.mutateAsync({ currentPassword, newPassword });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setPassMsg({
        tone: 'success',
        text: 'Password updated; the spending key was re-encrypted on the server.',
      });
    } catch (err) {
      setPassMsg({
        tone: 'error',
        text: err instanceof Error ? err.message : 'Failed to change password',
      });
    }
  };

  return (
    <div className={s.stack}>
      <Card title="Company and administrator profile">
        <form onSubmit={saveProfile} className={s.form}>
          <div className={s.grid}>
            <TextField
              label="Company name"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
            />
            <TextField
              label="Administrator name"
              value={adminName}
              onChange={(e) => setAdminName(e.target.value)}
            />
          </div>
          <TextField
            label="Login"
            value={settings.adminLogin}
            disabled
            hint="The login cannot be changed"
          />

          {profileSaved && <Notice tone="success">Company details saved.</Notice>}
          <div className={s.footer}>
            <Button type="submit" loading={updateCompany.isPending}>
              Save changes
            </Button>
          </div>
        </form>
      </Card>

      <Card
        title="Change master password"
        description="This password encrypts the spending key (Argon2id + XChaCha20-Poly1305). When you change it, the key is re-encrypted automatically."
      >
        <form onSubmit={handlePasswordSubmit} className={s.form}>
          {passMsg && <Notice tone={passMsg.tone}>{passMsg.text}</Notice>}

          <TextField
            label="Current password"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
          <div className={s.grid}>
            <TextField
              label="New password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              hint={newPassword ? `Strength: ${strength.label}` : undefined}
            />
            <TextField
              label="Confirm new password"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>

          <div className={s.footer}>
            <Button type="submit" variant="secondary" loading={changePassword.isPending}>
              Update password and re-encrypt key
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};
