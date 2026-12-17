// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 3: a new company wallet with a seed phrase check, or an import.
import React, { useState } from 'react';
import { KeyRound, PlusCircle, RotateCcw } from 'lucide-react';
import { getFieldErrors, hasCode } from '../../../../../shared/domain/errors';
import { canCopy, copyText } from '../../../../../shared/lib/clipboard';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { SeedGrid } from '../../../../../shared/ui/SeedGrid/SeedGrid';
import { SEED_CHECK_POSITIONS } from '../../../domain/setupRules';
import { CreatedWallet, SeedWords, WalletImport } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { SeedCheck } from '../SeedCheck/SeedCheck';
import { StepLayout } from '../StepLayout/StepLayout';
import { CreateWalletForm } from './CreateWalletForm';
import { ImportWalletForm } from './ImportWalletForm';
import s from './StepWallet.module.css';

type WalletMode = 'create' | 'import';

const WalletModeTabs: React.FC<{ mode: WalletMode; onChange: (mode: WalletMode) => void }> = ({
  mode,
  onChange,
}) => {
  const tab = (value: WalletMode, label: string, icon: React.ReactNode) => (
    <button
      type="button"
      role="tab"
      aria-selected={mode === value}
      className={`${s.segment} ${mode === value ? s.segmentActive : ''}`}
      onClick={() => onChange(value)}
    >
      {icon} {label}
    </button>
  );
  return (
    <div className={s.segmented} role="tablist" aria-label="Wallet mode">
      {tab('create', 'Create new', <PlusCircle size={16} />)}
      {tab('import', 'Import', <KeyRound size={16} />)}
    </div>
  );
};

const ConfirmSeedForm: React.FC<{
  wallet: CreatedWallet | null;
  isSaving: boolean;
  error: unknown;
  onConfirm: (words: SeedWords) => void;
  onStartOver: () => void;
}> = ({ wallet, isSaving, error, onConfirm, onStartOver }) => {
  const [words, setWords] = useState<SeedWords>({});
  const [isRevealed, setIsRevealed] = useState(true);
  const [isIncomplete, setIsIncomplete] = useState(false);

  const handleChange = (next: SeedWords) => {
    setIsIncomplete(false);
    setWords(next);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (SEED_CHECK_POSITIONS.some((position) => !words[position]?.trim())) {
      setIsIncomplete(true);
      return;
    }
    onConfirm(words);
  };

  const copySeed = wallet && canCopy() ? () => void copyText(wallet.seedPhrase.join(' ')) : undefined;
  const wrongWords = hasCode(error, 'wrong_seed_words')
    ? 'Check words do not match. Compare with the phrase you wrote down.'
    : getFieldErrors(error).words;

  return (
    <StepLayout
      step={3}
      total={SETUP_TOTAL_STEPS}
      title="Company wallet"
      onSubmit={handleSubmit}
      primary={{ label: 'Confirm', type: 'submit', loading: isSaving }}
    >
      {wallet ? (
        <>
          <SeedGrid
            words={wallet.seedPhrase}
            revealed={isRevealed}
            onToggleReveal={() => setIsRevealed((value) => !value)}
            onCopy={copySeed}
          />
          <Notice tone="warning" title={`Wallet birthday: block ${wallet.birthdayHeight}`}>
            Write this number down next to the words, it makes a restore much faster. The words are
            shown only now.
          </Notice>
        </>
      ) : (
        <Notice tone="warning" title="The seed phrase cannot be shown again">
          If you wrote it down, enter the words below. If not, create a new wallet: the previous one
          never had an address, so no money can be lost.
        </Notice>
      )}
      <SeedCheck
        words={words}
        error={isIncomplete ? 'Enter all the words' : wrongWords}
        onChange={handleChange}
      />
      <Button
        variant="ghost"
        size="sm"
        className={s.startOver}
        disabled={isSaving}
        onClick={onStartOver}
      >
        <RotateCcw size={14} /> Create another wallet
      </Button>
    </StepLayout>
  );
};

export const StepWallet: React.FC<{
  isSeedPending: boolean;
  isSaving: boolean;
  error: unknown;
  onBack?: () => void;
  onCreate: (password: string, onCreated: (wallet: CreatedWallet) => void) => void;
  onConfirm: (words: SeedWords) => void;
  onImport: (wallet: WalletImport) => void;
  onClearError: () => void;
}> = ({ isSeedPending, isSaving, error, onBack, onCreate, onConfirm, onImport, onClearError }) => {
  const [mode, setMode] = useState<WalletMode>('create');
  // **Important: the seed phrase lives only here and disappears together with the step
  const [wallet, setWallet] = useState<CreatedWallet | null>(null);
  const [isStartingOver, setIsStartingOver] = useState(false);

  const handleCreate = (password: string) => {
    setIsStartingOver(isSeedPending);
    onCreate(password, (created) => {
      setWallet(created);
      setIsStartingOver(false);
    });
  };

  const handleImport = (imported: WalletImport) => {
    setIsStartingOver(isSeedPending);
    onImport(imported);
  };

  // After a restart the wallet has forgotten the phrase, so only a new one can help
  const isPhraseLost = hasCode(error, 'wallet_locked');

  if (isSeedPending && !isStartingOver && !isPhraseLost) {
    return (
      <ConfirmSeedForm
        wallet={wallet}
        isSaving={isSaving}
        error={error}
        onConfirm={onConfirm}
        onStartOver={() => {
          onClearError();
          setWallet(null);
          setIsStartingOver(true);
        }}
      />
    );
  }

  const formProps = {
    isSaving,
    error,
    onBack,
    tabs: (
      <>
        <WalletModeTabs
          mode={mode}
          onChange={(next) => {
            onClearError();
            setIsStartingOver(isSeedPending);
            setMode(next);
          }}
        />
        {isPhraseLost && (
          <Notice tone="warning" title="The wallet service was restarted">
            The words can no longer be checked. Create a new wallet, the previous one never had an
            address.
          </Notice>
        )}
      </>
    ),
  };
  return mode === 'create' ? (
    <CreateWalletForm {...formProps} onCreate={handleCreate} />
  ) : (
    <ImportWalletForm {...formProps} onImport={handleImport} />
  );
};
