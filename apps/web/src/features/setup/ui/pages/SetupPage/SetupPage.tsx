// SPDX-License-Identifier: AGPL-3.0-or-later
// First-run wizard. The server decides which step is open, so a reload continues from it.
import React, { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { getErrorMessage, isFieldError } from '../../../../../shared/domain/errors';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Loader } from '../../../../../shared/ui/Loader/Loader';
import { MessageCard } from '../../../../../shared/ui/MessageCard/MessageCard';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { useAuthStore } from '../../../../auth';
import { CompanySettings } from '../../../../settings';
import { SetupStep } from '../../../domain/setupTypes';
import { SetupStepper } from '../../components/SetupStepper/SetupStepper';
import { StepCompanyAccount } from '../../components/StepCompanyAccount/StepCompanyAccount';
import { StepDone } from '../../components/StepDone/StepDone';
import { StepNetwork } from '../../components/StepNetwork/StepNetwork';
import { StepPayouts } from '../../components/StepPayouts/StepPayouts';
import { StepWallet } from '../../components/StepWallet/StepWallet';
import { useSetupAction } from '../../hooks/useSetupAction';
import { useSetupStatus } from '../../hooks/useSetupStatus';
import { SETUP_STEPS } from '../../setupSteps';
import logo from '../../../../../public/logo-128.png';
import s from './SetupPage.module.css';

// These errors are shown next to their fields, the rest above the step
const FIELD_ERROR_CODES = [
  'login_taken',
  'same_password',
  'wrong_seed_words',
  'invalid_seed',
  'insecure_url',
  'wallet_locked',
];

function getScreen(step: SetupStep, isNetworkChecked: boolean): number {
  switch (step) {
    case 'company':
      return 1;
    case 'wallet':
      return isNetworkChecked ? 3 : 2;
    case 'seed_confirmation':
      return 3;
    case 'settings':
      return 4;
    case 'completed':
      return 5;
  }
}

export const SetupPage: React.FC = () => {
  const navigate = useNavigate();
  const { session, setupGateway } = useContainer();
  const user = useAuthStore((state) => state.user);
  const status = useSetupStatus();
  const action = useSetupAction();
  const [isNetworkChecked, setIsNetworkChecked] = useState(false);
  const [savedSettings, setSavedSettings] = useState<CompanySettings | null>(null);

  if (!status.data) {
    if (!status.error) return <Loader />;
    return (
      <MessageCard title="Setup is not available now">
        <ErrorNotice error={status.error} />
        <Button loading={status.isFetching} onClick={() => void status.refetch()}>
          Try again
        </Button>
      </MessageCard>
    );
  }

  const { step } = status.data;
  if (step === 'completed' && !savedSettings) {
    return (
      <MessageCard title="Setup is already complete">
        <Notice tone="warning" title="Setup wizard closed">
          The system is already set up. The accountant can change the settings after signing in.
        </Notice>
        <Button onClick={() => navigate('/login', { replace: true })}>
          {user ? 'Open Zeld' : 'Go to sign-in'}
        </Button>
      </MessageCard>
    );
  }
  // While the company is being created, the server is already ahead of the session
  if (step !== 'company' && !user && !action.isRunning) return <Navigate to="/login" replace />;

  const screen = getScreen(step, isNetworkChecked);
  const isPageError = Boolean(action.error) && !isFieldError(action.error, FIELD_ERROR_CODES);
  const stepProps = { isSaving: action.isRunning, error: action.error };

  return (
    <div className={s.window}>
      <aside className={s.sidebar}>
        <div className={s.brand}>
          <img src={logo} alt="" className={s.logo} />
          <span className={s.brandName}>Zeld</span>
          <span className={s.brandLabel}>First launch</span>
        </div>
        <SetupStepper steps={SETUP_STEPS} currentStep={screen} />
      </aside>

      <section className={s.content}>
        {isPageError && (
          <div className={s.error}>
            <Notice tone="error" title="This step is not finished">
              {getErrorMessage(action.error)}
            </Notice>
          </div>
        )}

        {screen === 1 && (
          <StepCompanyAccount
            {...stepProps}
            onSubmit={(company) =>
              void action.run(async () => session.open(await setupGateway.createCompany(company)))
            }
          />
        )}
        {screen === 2 && (
          <StepNetwork
            onNext={() => {
              action.clearError();
              setIsNetworkChecked(true);
            }}
          />
        )}
        {screen === 3 && (
          <StepWallet
            {...stepProps}
            isSeedPending={step === 'seed_confirmation'}
            onBack={step === 'wallet' ? () => setIsNetworkChecked(false) : undefined}
            onCreate={(password, onCreated) =>
              void action.run(async () => onCreated(await setupGateway.createWallet(password)))
            }
            onConfirm={(words) => void action.run(() => setupGateway.confirmSeed(words))}
            onImport={(wallet) => void action.run(() => setupGateway.importWallet(wallet))}
            onClearError={action.clearError}
          />
        )}
        {screen === 4 && (
          <StepPayouts
            {...stepProps}
            onSubmit={(settings) =>
              void action.run(async () => setSavedSettings(await setupGateway.complete(settings)))
            }
          />
        )}
        {screen === 5 && savedSettings && (
          <StepDone
            settings={savedSettings}
            login={user?.login}
            onFinish={() => navigate('/app', { replace: true })}
          />
        )}
      </section>
    </div>
  );
};
