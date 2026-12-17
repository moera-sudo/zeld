// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Check, Download, ShieldAlert } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { CompleteSetupResult, SetupDraft } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepSummaryBackup.module.css';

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
    `Company “${result.companyName}” and administrator ${draft.adminLogin} created`,
    `${draft.network.toUpperCase()} network and lightwalletd connected`,
    'Shielded wallet initialized and encrypted with your password',
    `Salaries in ${draft.salaryCurrency}, rate source: ${draft.rateSource}`,
  ];

  return (
    <StepLayout
      step={5}
      total={SETUP_TOTAL_STEPS}
      title="The system is ready. Download a backup to continue."
      primary={{ label: 'Open Zeld', disabled: !draft.backupDownloaded, onClick: onFinish }}
    >
      <ul className={s.checklist}>
        {checklist.map((item) => (
          <li key={item} className={s.checkItem}>
            <span className={s.checkIcon}>
              <Check size={14} />
            </span>
            {item}
          </li>
        ))}
      </ul>

      <div className={s.backup}>
        <div className={s.backupHead}>
          <ShieldAlert size={20} className={s.backupIcon} />
          <div>
            <div className={s.backupTitle}>Required backup (.zeldbackup)</div>
            <p className={s.backupText}>
              Without this file and your password, funds cannot be recovered if the server
              fails.
            </p>
          </div>
        </div>
        <Button variant="secondary" loading={downloading} onClick={handleDownload}>
          {!downloading && <Download size={18} />}
          Download .zeldbackup
        </Button>
      </div>

      {draft.backupDownloaded && (
        <Notice tone="success">Backup downloaded. You can now sign in.</Notice>
      )}
    </StepLayout>
  );
};
