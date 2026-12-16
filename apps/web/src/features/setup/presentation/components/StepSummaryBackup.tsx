import React, { useState } from 'react';
import { CheckCircle2, Download, ShieldAlert } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import { Banner, Button } from '../../../../shared/ui/primitives';
import { CompleteSetupResult, SetupDraft } from '../../domain/setupTypes';

export const StepSummaryBackup: React.FC<{
  draft: SetupDraft;
  result: CompleteSetupResult;
  onBackupDownloaded: () => void;
  onFinish: () => void;
}> = ({ draft, result, onBackupDownloaded, onFinish }) => {
  const { setupGateway } = useContainer();
  const [downloading, setDownloading] = useState(false);

  const handleDownload = async () => {
    setDownloading(true);
    try {
      const blob = await setupGateway.downloadBackup(draft.password);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${draft.companyName.toLowerCase().replace(/\s+/g, '-')}.zeldbackup`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      onBackupDownloaded();
    } finally {
      setDownloading(false);
    }
  };

  const checklist = [
    `Компания «${result.companyName}» и администратор ${draft.adminLogin} созданы`,
    `Сеть ${draft.network.toUpperCase()} и lightwalletd подключены`,
    'Shielded-кошелёк инициализирован и зашифрован вашим паролем',
    `Оклады в ${draft.salaryCurrency}, источник курса: ${draft.rateSource}`,
  ];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-white">5. Итог и резервная копия</h2>
        <p className="text-sm text-gray-400">
          Система готова к работе. Скачайте резервную копию зашифрованного ключа, чтобы продолжить.
        </p>
      </div>

      <ul className="space-y-2 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-4">
        {checklist.map((item) => (
          <li key={item} className="flex items-center gap-2.5 text-sm text-gray-200">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
            <span>{item}</span>
          </li>
        ))}
      </ul>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 space-y-3">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
          <div className="text-sm text-amber-100">
            <div className="font-semibold">Обязательная резервная копия (.zeldbackup)</div>
            <p className="mt-0.5 text-xs text-amber-200/80">
              Без этого файла и вашего пароля восстановить средства при падении сервера будет
              невозможно. Кнопка «Открыть Zeld» разблокируется после скачивания.
            </p>
          </div>
        </div>

        <Button
          type="button"
          variant="secondary"
          loading={downloading}
          onClick={handleDownload}
        >
          <Download className="h-4 w-4" />
          Скачать .zeldbackup
        </Button>
      </div>

      {draft.backupDownloaded && (
        <Banner tone="success">
          Резервная копия скачана. Теперь вы можете перейти ко входу в систему.
        </Banner>
      )}

      <div className="flex justify-end pt-2">
        <Button type="button" disabled={!draft.backupDownloaded} onClick={onFinish}>
          Открыть Zeld
        </Button>
      </div>
    </div>
  );
};