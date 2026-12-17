import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { ShieldCheck } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import { Banner, Card } from '../../../../shared/ui/primitives';
import { Stepper } from '../../../../shared/ui/Stepper';
import { useSystemBootStatus } from '../../../auth';
import { CompleteSetupResult, SetupDraft } from '../../domain/setupTypes';
import { StepCompanyAccount } from '../components/StepCompanyAccount';
import { StepCurrencySchedule } from '../components/StepCurrencySchedule';
import { StepNetwork } from '../components/StepNetwork';
import { StepSummaryBackup } from '../components/StepSummaryBackup';
import { StepWallet } from '../components/StepWallet';

const STEPS = [
  { id: 1, title: 'Company' },
  { id: 2, title: 'Network' },
  { id: 3, title: 'Wallet' },
  { id: 4, title: 'Currency' },
  { id: 5, title: 'Backup' },
];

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
      <div className="mx-auto max-w-md space-y-4">
        <Banner tone="warning" title="Setup wizard closed">
          The system is already initialized. Settings are available only to the administrator after signing in.
        </Banner>
        <button
          type="button"
          onClick={() => navigate('/login', { replace: true })}
          className="text-sm font-medium text-emerald-400 underline"
        >
          Go to the sign-in page
        </button>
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
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-xl font-semibold text-white">Zeld first launch</h1>
          <p className="text-xs text-gray-400">
            Set up your company's private payroll infrastructure
          </p>
        </div>
      </div>

      <Card>
        <Stepper steps={STEPS} currentStep={step} />

        {submitError && (
          <div className="mb-4">
            <Banner tone="error" title="Initialization error">
              {submitError}
            </Banner>
          </div>
        )}

        {step === 1 && (
          <StepCompanyAccount draft={draft} onNext={(p) => updateAndGo(p, 2)} />
        )}
        {step === 2 && (
          <StepNetwork
            draft={draft}
            onBack={() => setStep(1)}
            onNext={(p) => updateAndGo(p, 3)}
          />
        )}
        {step === 3 && (
          <StepWallet
            draft={draft}
            onBack={() => setStep(2)}
            onNext={(p) => updateAndGo(p, 4)}
          />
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
      </Card>
    </div>
  );
};