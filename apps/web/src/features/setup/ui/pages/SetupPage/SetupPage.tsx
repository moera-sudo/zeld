// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { useSystemBootStatus } from '../../../../auth';
import { CompleteSetupResult, SetupDraft } from '../../../domain/setupTypes';
import { SetupStepper } from '../../components/SetupStepper/SetupStepper';
import { StepCompanyAccount } from '../../components/StepCompanyAccount/StepCompanyAccount';
import { StepCurrencySchedule } from '../../components/StepCurrencySchedule/StepCurrencySchedule';
import { StepNetwork } from '../../components/StepNetwork/StepNetwork';
import { StepSummaryBackup } from '../../components/StepSummaryBackup/StepSummaryBackup';
import { StepWallet } from '../../components/StepWallet/StepWallet';
import { SETUP_STEPS } from '../../setupSteps';
import s from './SetupPage.module.css';

const INITIAL_DRAFT: SetupDraft = {
  companyName: '',
  adminName: '',
  adminLogin: 'admin',
  password: '',
  network: 'testnet',
  lightwalletdUrl: 'https://testnet.zec.rocks:443',
  lightwalletdVerified: false,
  walletMode: 'create',
  generatedWords: [],
  importSecret: '',
  walletAddress: '',
  walletVerifiedWords: false,
  salaryCurrency: 'USD',
  rateSource: 'coingecko',
  timezone: 'Asia/Almaty',
  paydayRule: 'day_25_10_00',
  backupDownloaded: false,
};

export const SetupPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { completeSetupUseCase } = useContainer();
  const { data: bootStatus } = useSystemBootStatus();

  const [step, setStep] = useState(1);
  const [draft, setDraft] = useState<SetupDraft>(INITIAL_DRAFT);
  const [saving, setSaving] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [setupResult, setSetupResult] = useState<CompleteSetupResult | null>(null);

  // If the system is already set up and we are not on the final backup step 5, close /setup
  if (bootStatus?.initialized && step < 5) {
    return (
      <div className={s.closed}>
        <h1 className={s.closedTitle}>Setup is already complete</h1>
        <Notice tone="warning" title="Setup wizard closed">
          The system is already initialized. Settings are available only to the administrator
          after signing in.
        </Notice>
        <Button onClick={() => navigate('/login', { replace: true })}>Go to sign-in</Button>
      </div>
    );
  }

  const updateAndGo = (patch: Partial<SetupDraft>, nextStep: number) => {
    setDraft((prev) => ({ ...prev, ...patch }));
    setStep(nextStep);
  };

  const handleCompleteSetup = async (patch: Partial<SetupDraft>) => {
    const merged: SetupDraft = { ...draft, ...patch };
    setDraft(merged);
    setSaving(true);
    setSubmitError(null);
    try {
      const res = await completeSetupUseCase(merged);
      setSetupResult(res);
      await qc.invalidateQueries({ queryKey: ['system-boot-status'] });
      setStep(5);
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : 'Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={s.window}>
      <aside className={s.sidebar}>
        <div className={s.brand}>
          <span className={s.brandName}>Zeld</span>
          <span className={s.brandLabel}>First launch</span>
        </div>
        <SetupStepper steps={SETUP_STEPS} currentStep={step} />
      </aside>

      <section className={s.content}>
        {submitError && (
          <div className={s.error}>
            <Notice tone="error" title="Initialization error">
              {submitError}
            </Notice>
          </div>
        )}

        {step === 1 && <StepCompanyAccount draft={draft} onNext={(p) => updateAndGo(p, 2)} />}
        {step === 2 && (
          <StepNetwork draft={draft} onBack={() => setStep(1)} onNext={(p) => updateAndGo(p, 3)} />
        )}
        {step === 3 && (
          <StepWallet draft={draft} onBack={() => setStep(2)} onNext={(p) => updateAndGo(p, 4)} />
        )}
        {step === 4 && (
          <StepCurrencySchedule
            draft={draft}
            saving={saving}
            onBack={() => setStep(3)}
            onSaveAndContinue={handleCompleteSetup}
          />
        )}
        {step === 5 && setupResult && (
          <StepSummaryBackup
            draft={draft}
            result={setupResult}
            onBackupDownloaded={() => setDraft((p) => ({ ...p, backupDownloaded: true }))}
            onFinish={() => navigate('/login', { replace: true })}
          />
        )}
      </section>
    </div>
  );
};
