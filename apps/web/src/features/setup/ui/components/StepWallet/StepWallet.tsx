// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { KeyRound, PlusCircle } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextArea } from '../../../../../shared/ui/TextArea/TextArea';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { SetupDraft, WalletMode } from '../../../domain/setupTypes';
import {
  SEED_CHECK_INDICES,
  validateImportSecret,
  verifySeedCheckWords,
} from '../../../domain/setupValidation';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { SeedGrid } from '../../../../../shared/ui/SeedGrid/SeedGrid';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepWallet.module.css';

export const StepWallet: React.FC<{
  draft: SetupDraft;
  onBack: () => void;
  onNext: (patch: Partial<SetupDraft>) => void;
}> = ({ draft, onBack, onNext }) => {
  const { setupGateway } = useContainer();

  const [mode, setMode] = useState<WalletMode>(draft.walletMode);
  const [words, setWords] = useState<string[]>(draft.generatedWords);
  const [address, setAddress] = useState<string>(draft.walletAddress);
  const [revealSeed, setRevealSeed] = useState(false);
  const [generating, setGenerating] = useState(false);

  // Check words #3, #11, #19
  const [w3, setW3] = useState('');
  const [w11, setW11] = useState('');
  const [w19, setW19] = useState('');
  const [seedError, setSeedError] = useState<string | null>(null);

  // Import mode
  const [importSecret, setImportSecret] = useState(draft.importSecret);
  const [importError, setImportError] = useState<string | null>(null);

  const handleGenerate = async () => {
    setGenerating(true);
    setSeedError(null);
    try {
      const res = await setupGateway.generateWallet();
      setWords(res.words);
      setAddress(res.unifiedAddress);
      setRevealSeed(true);
    } finally {
      setGenerating(false);
    }
  };

  const handleCopySeed = async () => {
    if (words.length === 0) return;
    await navigator.clipboard.writeText(words.join(' '));
  };

  const handleContinue = () => {
    if (mode === 'create') {
      if (words.length !== 24) {
        setSeedError('Generate the wallet first');
        return;
      }
      if (!verifySeedCheckWords(words, { w3, w11, w19 })) {
        setSeedError('Check words do not match. Compare with the phrase you wrote down.');
        return;
      }
      onNext({
        walletMode: 'create',
        generatedWords: words,
        walletAddress: address,
        walletVerifiedWords: true,
        importSecret: '',
      });
      return;
    }

    const check = validateImportSecret(importSecret);
    if (!check.valid) {
      setImportError(check.reason ?? 'Invalid key format');
      return;
    }
    onNext({
      walletMode: 'import',
      importSecret: importSecret.trim(),
      generatedWords: [],
      walletVerifiedWords: false,
    });
  };

  const checkField = (n: number, value: string, set: (v: string) => void) => (
    <TextField
      label={`Word #${n}`}
      placeholder={`word #${n}`}
      autoComplete="off"
      value={value}
      onChange={(e) => {
        set(e.target.value);
        setSeedError(null);
      }}
    />
  );

  return (
    <StepLayout
      step={3}
      total={SETUP_TOTAL_STEPS}
      title="Company wallet"
      onBack={onBack}
      primary={{ label: 'Next', onClick: handleContinue }}
    >
      <div className={s.segmented} role="tablist" aria-label="Wallet mode">
        <button
          type="button"
          role="tab"
          aria-selected={mode === 'create'}
          className={`${s.segment} ${mode === 'create' ? s.segmentActive : ''}`}
          onClick={() => setMode('create')}
        >
          <PlusCircle size={16} /> Create new
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === 'import'}
          className={`${s.segment} ${mode === 'import' ? s.segmentActive : ''}`}
          onClick={() => setMode('import')}
        >
          <KeyRound size={16} /> Import
        </button>
      </div>

      {mode === 'create' && words.length === 0 && (
        <div className={s.generate}>
          <p className={s.generateText}>
            The server will generate a 24-word seed phrase and immediately encrypt the spending
            key with your password. Once the wizard is finished, the seed phrase will never be
            shown again.
          </p>
          <Button loading={generating} onClick={handleGenerate}>
            Generate 24 words
          </Button>
          {seedError && <span className={s.error}>{seedError}</span>}
        </div>
      )}

      {mode === 'create' && words.length > 0 && (
        <>
          <SeedGrid
            words={words}
            revealed={revealSeed}
            onToggleReveal={() => setRevealSeed((v) => !v)}
            onCopy={handleCopySeed}
          />
          <div className={s.check}>
            <span className={s.checkTitle}>
              Backup check: enter words #{SEED_CHECK_INDICES.join(', #')}
            </span>
            <div className={s.checkRow}>
              {checkField(3, w3, setW3)}
              {checkField(11, w11, setW11)}
              {checkField(19, w19, setW19)}
            </div>
            {seedError && <span className={s.error}>{seedError}</span>}
          </div>
        </>
      )}

      {mode === 'import' && (
        <>
          <TextArea
            label="Seed phrase (24 space-separated words) or Unified Spending Key"
            rows={4}
            monospace
            value={importSecret}
            placeholder="word1 word2 ... word24"
            error={importError ?? undefined}
            onChange={(e) => {
              setImportSecret(e.target.value);
              setImportError(null);
            }}
          />
          <Notice tone="warning">
            The key is encrypted with your administrator password and stored only on this server.
          </Notice>
        </>
      )}
    </StepLayout>
  );
};
