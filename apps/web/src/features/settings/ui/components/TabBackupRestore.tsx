import React, { useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import { PasswordPromptModal } from '../../../../shared/ui/Modal';
import { Banner, Button, Card, Input } from '../../../../shared/ui/primitives';
import { AdminSettings } from '../../domain/settingsTypes';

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
      setRestoreMsg({
        tone: 'success',
        text: 'Key and configuration restored from the backup.',
      });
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
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h3 className="text-base font-semibold text-white">Download backup</h3>
          <p className="text-xs text-gray-400">
            The .zeldbackup file contains the encrypted spending key and company settings. Downloading it
            requires the administrator password.
          </p>
        </div>

        <div>
          <Button type="button" variant="secondary" onClick={() => setDownloadPromptOpen(true)}>
            <Download className="h-4 w-4" />
            Download .zeldbackup
          </Button>
        </div>
      </Card>

      <Card>
        <form onSubmit={handleRestore} className="space-y-4">
          <div>
            <h3 className="text-base font-semibold text-white">Restore from backup</h3>
            <p className="text-xs text-gray-400">
              Upload a previously saved .zeldbackup file and enter the password it was
              encrypted with.
            </p>
          </div>

          {restoreMsg && <Banner tone={restoreMsg.tone}>{restoreMsg.text}</Banner>}

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Backup file</label>
            <input
              type="file"
              accept=".zeldbackup,.json"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="block w-full rounded-xl border border-[#25354f] bg-[#0b111c] p-2.5 text-sm text-gray-300 file:mr-3 file:rounded-lg file:border-0 file:bg-[#182235] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white"
            />
          </div>

          <Input
            label="Backup password"
            type="password"
            value={restorePassword}
            onChange={(e) => setRestorePassword(e.target.value)}
            placeholder="••••••••••••"
          />

          <div className="flex justify-end">
            <Button type="submit" variant="danger" loading={restoring}>
              <Upload className="h-4 w-4" />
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