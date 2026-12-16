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
      setRestoreMsg({ tone: 'error', text: 'Выберите файл .zeldbackup' });
      return;
    }
    if (!restorePassword) {
      setRestoreMsg({ tone: 'error', text: 'Введите пароль от резервной копии' });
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
        text: 'Ключ и конфигурация успешно восстановлены из резервной копии.',
      });
    } catch (err) {
      setRestoreMsg({
        tone: 'error',
        text: err instanceof Error ? err.message : 'Ошибка восстановления',
      });
    } finally {
      setRestoring(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h3 className="text-base font-semibold text-white">Скачать резервную копию</h3>
          <p className="text-xs text-gray-400">
            Файл .zeldbackup содержит зашифрованный ключ трат и настройки компании. Для выгрузки
            требуется пароль администратора.
          </p>
        </div>

        <div>
          <Button type="button" variant="secondary" onClick={() => setDownloadPromptOpen(true)}>
            <Download className="h-4 w-4" />
            Скачать .zeldbackup
          </Button>
        </div>
      </Card>

      <Card>
        <form onSubmit={handleRestore} className="space-y-4">
          <div>
            <h3 className="text-base font-semibold text-white">Восстановление из копии</h3>
            <p className="text-xs text-gray-400">
              Загрузите ранее сохранённый файл .zeldbackup и введите пароль, которым он был
              зашифрован.
            </p>
          </div>

          {restoreMsg && <Banner tone={restoreMsg.tone}>{restoreMsg.text}</Banner>}

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-gray-200">Файл резервной копии</label>
            <input
              type="file"
              accept=".zeldbackup,.json"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="block w-full rounded-xl border border-[#25354f] bg-[#0b111c] p-2.5 text-sm text-gray-300 file:mr-3 file:rounded-lg file:border-0 file:bg-[#182235] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white"
            />
          </div>

          <Input
            label="Пароль от бэкапа"
            type="password"
            value={restorePassword}
            onChange={(e) => setRestorePassword(e.target.value)}
            placeholder="••••••••••••"
          />

          <div className="flex justify-end">
            <Button type="submit" variant="danger" loading={restoring}>
              <Upload className="h-4 w-4" />
              Восстановить из .zeldbackup
            </Button>
          </div>
        </form>
      </Card>

      <PasswordPromptModal
        open={downloadPromptOpen}
        onClose={() => setDownloadPromptOpen(false)}
        title="Выгрузка резервной копии"
        actionSummary={`Скачать зашифрованный .zeldbackup для компании «${settings.companyName}».`}
        confirmLabel="Скачать бэкап"
        onConfirm={handleDownloadBackup}
      />
    </div>
  );
};