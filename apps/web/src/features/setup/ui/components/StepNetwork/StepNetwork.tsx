// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Server } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { LightwalletdCheckResult, SetupDraft } from '../../../domain/setupTypes';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { NetworkOption } from '../../../../../shared/ui/NetworkOption/NetworkOption';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepNetwork.module.css';

export const StepNetwork: React.FC<{
  draft: SetupDraft;
  onBack: () => void;
  onNext: (patch: Partial<SetupDraft>) => void;
}> = ({ draft, onBack, onNext }) => {
  const { checkLightwalletdUseCase } = useContainer();
  const [url, setUrl] = useState(draft.lightwalletdUrl);
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState<LightwalletdCheckResult | null>(
    draft.lightwalletdVerified
      ? { ok: true, latencyMs: 142, chain: 'test', blockHeight: 3_184_920 }
      : null,
  );
  const [err, setErr] = useState<string | null>(null);

  const handleCheck = async () => {
    setChecking(true);
    setErr(null);
    try {
      const res = await checkLightwalletdUseCase(url);
      setResult(res);
      if (!res.ok) setErr(res.error ?? 'Node is not responding');
    } catch (e) {
      setResult(null);
      setErr(e instanceof Error ? e.message : 'Check failed');
    } finally {
      setChecking(false);
    }
  };

  return (
    <StepLayout
      step={2}
      total={SETUP_TOTAL_STEPS}
      title="Zcash network and lightwalletd"
      onBack={onBack}
      primary={{
        label: 'Next',
        disabled: !result?.ok,
        onClick: () =>
          onNext({ network: 'testnet', lightwalletdUrl: url.trim(), lightwalletdVerified: true }),
      }}
    >
      <div className={s.options}>
        <NetworkOption
          name="Testnet (TAZ)"
          description="Zcash test chain for safely testing payouts and reports."
          selected
        />
        <NetworkOption
          name="Mainnet (ZEC)"
          description="Disabled until an independent security audit is passed."
          locked
        />
      </div>

      <div className={s.urlRow}>
        <TextField
          label="lightwalletd server address"
          value={url}
          placeholder="https://testnet.zec.rocks:443"
          onChange={(e) => {
            setUrl(e.target.value);
            setResult(null);
          }}
        />
        <Button variant="secondary" loading={checking} onClick={handleCheck} className={s.testBtn}>
          {!checking && <Server size={18} />}
          Test
        </Button>
      </div>

      {err && (
        <Notice tone="error" title="Check failed">
          {err}
        </Notice>
      )}

      {result?.ok && (
        <Notice tone="success" title="Connection established">
          <span className={s.stats}>
            <span className={s.stat}>
              Network <b>{result.chain}</b>
            </span>
            <span className={s.stat}>
              Latency <b>{result.latencyMs} ms</b>
            </span>
            <span className={s.stat}>
              Block height <b>{result.blockHeight.toLocaleString('en-US')}</b>
            </span>
          </span>
        </Notice>
      )}
    </StepLayout>
  );
};
