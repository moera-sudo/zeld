// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { KeyRound, PlusCircle, ShieldAlert } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import {
  SEED_CHECK_INDICES,
  validateImportSecret,
  verifySeedCheckWords,
} from '../../../../../shared/domain/security';
import { AddressChip } from '../../../../../shared/ui/AddressChip/AddressChip';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PasswordPromptModal } from '../../../../../shared/ui/PasswordPromptModal/PasswordPromptModal';
import { SeedGrid } from '../../../../../shared/ui/SeedGrid/SeedGrid';
import { SegmentedControl } from '../../../../../shared/ui/SegmentedControl/SegmentedControl';
import { TazAmount } from '../../../../../shared/ui/TazAmount/TazAmount';
import { TextArea } from '../../../../../shared/ui/TextArea/TextArea';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { AdminSettings } from '../../../domain/settingsTypes';
import { useSettingsMutations } from '../../hooks/useSettings';
import s from './TabWallet.module.css';

type WalletMode = 'create' | 'import';

const MODE_OPTIONS = [
  { value: 'create' as const, label: 'Create (24 words)', icon: <PlusCircle size={16} /> },
  { value: 'import' as const, label: 'Import', icon: <KeyRound size={16} /> },
];

export const TabWallet: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { settingsGateway } = useContainer();
  const { rotateWallet } = useSettingsMutations();

  const [showReplace, setShowReplace] = useState(false);
  const [mode, setMode] = useState<WalletMode>('create');
  const [words, setWords] = useState<string[]>([]);
  const [reveal, setReveal] = useState(false);
  const [generating, setGenerating] = useState(false);

  const [w3, setW3] = useState('');
  const [w11, setW11] = useState('');
  const [w19, setW19] = useState('');
  const [importSecret, setImportSecret] = useState('');
  const [formErr, setFormErr] = useState<string | null>(null);

  const [promptOpen, setPromptOpen] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleGenerate = async () => {
    setGenerating(true);
    setFormErr(null);
    try {
      const res = await settingsGateway.generateCandidateWallet();
      setWords(res.words);
      setReveal(true);
    } finally {
      setGenerating(false);
    }
  };

  const handlePrepareRotate = () => {
    setFormErr(null);
    if (mode === 'create') {
      if (words.length !== 24) {
        setFormErr('Generate a new seed phrase first');
        return;
      }
      if (!verifySeedCheckWords(words, { w3, w11, w19 })) {
        setFormErr('Check words #3, #11 or #19 do not match');
        return;
      }
    } else {
      const check = validateImportSecret(importSecret);
      if (!check.valid) {
        setFormErr(check.reason ?? 'Invalid key');
        return;
      }
    }
    setPromptOpen(true);
  };

  const handleConfirmRotate = async (currentPassword: string) => {
    await rotateWallet.mutateAsync({
      currentPassword,
      mode,
      words: mode === 'create' ? words : undefined,
      importSecret: mode === 'import' ? importSecret.trim() : undefined,
    });
    setShowReplace(false);
    setWords([]);
    setImportSecret('');
    setW3('');
    setW11('');
    setW19('');
    setSuccessMsg('Company wallet updated and encrypted with your password.');
  };

  const checkFields: [number, string, (v: string) => void][] = [
    [SEED_CHECK_INDICES[0], w3, setW3],
    [SEED_CHECK_INDICES[1], w11, setW11],
    [SEED_CHECK_INDICES[2], w19, setW19],
  ];

  return (
    <div className={s.stack}>
      <Card
        title="Current shielded wallet"
        description="After creation the seed phrase is never stored in plaintext and is not shown again."
        actions={
          <TazAmount amount={settings.shieldedBalance} usdPerZec={settings.usdPerZec} size="lg" />
        }
      >
        <div className={s.addressPanel}>
          <div className={s.address}>
            <span className={s.addressLabel}>Unified address for top-ups</span>
            <AddressChip address={settings.walletAddress} znsName={settings.znsName} />
          </div>
          <Button
            variant="secondary"
            onClick={() => {
              setShowReplace((v) => !v);
              setSuccessMsg(null);
            }}
          >
            {showReplace ? 'Hide wallet replacement' : 'Create or import a new one'}
          </Button>
        </div>

        {successMsg && <Notice tone="success">{successMsg}</Notice>}
      </Card>

      {showReplace && (
        <Card className={s.replaceCard}>
          <Notice tone="warning" title="Replacing the company wallet">
            Make sure you have backed up the current wallet or withdrawn its funds before replacing
            the key.
          </Notice>

          <SegmentedControl
            value={mode}
            options={MODE_OPTIONS}
            onChange={setMode}
            ariaLabel="Wallet mode"
          />

          {mode === 'create' &&
            (words.length === 0 ? (
              <div className={s.generate}>
                <Button loading={generating} onClick={handleGenerate}>
                  Generate 24 words
                </Button>
              </div>
            ) : (
              <>
                <SeedGrid
                  words={words}
                  revealed={reveal}
                  onToggleReveal={() => setReveal((v) => !v)}
                  onCopy={() => navigator.clipboard.writeText(words.join(' '))}
                />
                <div className={s.checkRow}>
                  {checkFields.map(([n, value, set]) => (
                    <TextField
                      key={n}
                      label={`Word #${n}`}
                      autoComplete="off"
                      value={value}
                      onChange={(e) => set(e.target.value)}
                    />
                  ))}
                </div>
              </>
            ))}

          {mode === 'import' && (
            <TextArea
              label="Seed phrase or Unified Spending Key"
              rows={4}
              monospace
              value={importSecret}
              onChange={(e) => setImportSecret(e.target.value)}
              placeholder="Paste a 24-word seed phrase or spending key..."
            />
          )}

          {formErr && <Notice tone="error">{formErr}</Notice>}

          <div className={s.footer}>
            <Button variant="danger" onClick={handlePrepareRotate}>
              <ShieldAlert size={16} />
              Apply new wallet
            </Button>
          </div>
        </Card>
      )}

      <PasswordPromptModal
        open={promptOpen}
        onClose={() => setPromptOpen(false)}
        title="Confirm wallet replacement"
        actionSummary={`Replace the current company wallet (${settings.znsName ?? settings.walletAddress.slice(0, 12)}) with a new key.`}
        confirmLabel="Encrypt and save"
        onConfirm={handleConfirmRotate}
      />
    </div>
  );
};
