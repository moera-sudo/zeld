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
    <div className="space-y-6">
      <Card>
        <form onSubmit={saveProfile} className="space-y-4">
          <h3 className="text-base font-semibold text-white">Company and administrator profile</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Company name"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
            />
            <Input
              label="Administrator name"
              value={adminName}
              onChange={(e) => setAdminName(e.target.value)}
            />
          </div>
          <Input label="Login" value={settings.adminLogin} disabled hint="The login cannot be changed" />

          {profileSaved && <Banner tone="success">Company details saved.</Banner>}
          <div className="flex justify-end">
            <Button type="submit" loading={updateCompany.isPending}>
              Save changes
            </Button>
          </div>
        </form>
      </Card>

      <Card>
        <form onSubmit={handlePasswordSubmit} className="space-y-4">
          <div>
            <h3 className="text-base font-semibold text-white">Change master password</h3>
            <p className="text-xs text-gray-400">
              This password encrypts the spending key (Argon2id + XChaCha20-Poly1305). When you change it,
              the key is re-encrypted automatically.
            </p>
          </div>

          {passMsg && <Banner tone={passMsg.tone}>{passMsg.text}</Banner>}

          <Input
            label="Current password"
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="New password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              hint={newPassword ? `Strength: ${strength.label}` : undefined}
            />
            <Input
              label="Confirm new password"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>

          <div className="flex justify-end">
            <Button type="submit" variant="secondary" loading={changePassword.isPending}>
              Update password and re-encrypt key
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};