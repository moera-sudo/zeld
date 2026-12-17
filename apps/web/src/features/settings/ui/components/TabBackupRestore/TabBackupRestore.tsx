// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { FileField } from '../../../../../shared/ui/FileField/FileField';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PasswordPromptModal } from '../../../../../shared/ui/PasswordPromptModal/PasswordPromptModal';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { AdminSettings } from '../../../domain/settingsTypes';
import s from './TabBackupRestore.module.css';

export const TabBackupRestore: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { settingsGateway } = useContainer();
  const [downloadPromptOpen, setDownloadPromptOpen] = useState(false);

  const [file, setFile] = useState<File | null>(null);
  const [restorePassword, setRestorePassword] = useState('');
  const [restoring, setRestoring] = useState(false);
  const [restoreMsg, setRestoreMsg] = useState<{ tone: 'success' | 'error'; text: string } | null>(
    null,
  );

  const handleDownloadBackup = async (password: string) => {
    const blob = await settingsGateway.downloadBackup(password);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${settings.companyName.toLowerCase().replace(/\s+/g, '-')}.zeldbackup`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const handleRestore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setRestoreMsg({ tone: 'error', text: 'Choose a .zeldbackup file' });
      return;
    }
    if (!restorePassword) {
      setRestoreMsg({ tone: 'error', text: 'Enter the backup password' });
      return;
    }
    setRestoring(true);
    setRestoreMsg(null);
    try {
      await settingsGateway.restoreFromBackup(file, restorePassword);
      setRestorePassword('');
      setFile(null);
      setRestoreMsg({ tone: 'success', text: 'Key and configuration restored from the backup.' });
    } catch (err) {
      setRestoreMsg({
        tone: 'error',
        text: err instanceof Error ? err.message : 'Restore failed',
      });
    } finally {
      setRestoring(false);
    }
  };

  return (
    <div className={s.stack}>
      <Card
        title="Download backup"
        description="The .zeldbackup file contains the encrypted spending key and company settings. Downloading it requires the administrator password."
      >
        <div>
          <Button variant="secondary" onClick={() => setDownloadPromptOpen(true)}>
            <Download size={18} />
            Download .zeldbackup
          </Button>
        </div>
      </Card>

      <Card
        title="Restore from backup"
        description="Upload a previously saved .zeldbackup file and enter the password it was encrypted with."
      >
        <form onSubmit={handleRestore} className={s.form}>
          {restoreMsg && <Notice tone={restoreMsg.tone}>{restoreMsg.text}</Notice>}

          <FileField
            label="Backup file"
            accept=".zeldbackup,.json"
            file={file}
            onChange={setFile}
          />

          <TextField
            label="Backup password"
            type="password"
            value={restorePassword}
            onChange={(e) => setRestorePassword(e.target.value)}
            placeholder="••••••••••••"
          />

          <div className={s.footer}>
            <Button type="submit" variant="danger" loading={restoring}>
              {!restoring && <Upload size={16} />}
              Restore from .zeldbackup
            </Button>
          </div>
        </form>
      </Card>

      <PasswordPromptModal
        open={downloadPromptOpen}
        onClose={() => setDownloadPromptOpen(false)}
        title="Backup download"
        actionSummary={`Download the encrypted .zeldbackup for “${settings.companyName}”.`}
        confirmLabel="Download backup"
        onConfirm={handleDownloadBackup}
      />
    </div>
  );
};
