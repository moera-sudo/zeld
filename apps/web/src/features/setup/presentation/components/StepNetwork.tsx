import React, { useState } from 'react';
import { CheckCircle2, Lock, Server } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import { Badge, Banner, Button, Input } from '../../../../shared/ui/primitives';
import { LightwalletdCheckResult, SetupDraft } from '../../domain/setupTypes';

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
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-white">2. Zcash network and lightwalletd</h2>
        <p className="text-sm text-gray-400">
          Choose a network and check that the sync server is reachable.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border-2 border-emerald-500/60 bg-emerald-500/5 p-4">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">Testnet (TAZ)</span>
            <Badge tone="emerald">Available</Badge>
          </div>
          <p className="mt-1.5 text-xs text-gray-400">
            Zcash test chain for safely testing payouts and reports.
          </p>
        </div>

        <div
          aria-disabled="true"
          className="cursor-not-allowed rounded-xl border border-[#1f2d45] bg-[#0b111c]/60 p-4 opacity-60"
        >
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 font-semibold text-gray-300">
              <Lock className="h-3.5 w-3.5" /> Mainnet (ZEC)
            </span>
            <Badge tone="amber">Locked</Badge>
          </div>
          <p className="mt-1.5 text-xs text-gray-400">
            Disabled until an independent security audit is passed.
          </p>
        </div>
      </div>

      <div className="space-y-3">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
          <div className="flex-1">
            <Input
              label="lightwalletd server address"
              value={url}
              onChange={(e) => {
                setUrl(e.target.value);
                setResult(null);
              }}
              placeholder="https://testnet.zec.rocks:443"
            />
          </div>
          <Button
            type="button"
            variant="secondary"
            loading={checking}
            onClick={handleCheck}
          >
            <Server className="h-4 w-4" />
            Test
          </Button>
        </div>

        {err && (
          <Banner tone="error" title="Check failed">
            {err}
          </Banner>
        )}

        {result?.ok && (
          <Banner tone="success" title="Connection established">
            <div className="flex flex-wrap items-center gap-4 pt-1">
              <span className="inline-flex items-center gap-1">
                <CheckCircle2 className="h-3.5 w-3.5" /> Network: <b>{result.chain}</b>
              </span>
              <span>
                Latency: <b>{result.latencyMs} ms</b>
              </span>
              <span>
                Block height: <b>{result.blockHeight.toLocaleString()}</b>
              </span>
            </div>
          </Banner>
        )}
      </div>

      <div className="flex justify-between pt-2">
        <Button type="button" variant="ghost" onClick={onBack}>
          Back
        </Button>
        <Button
          type="button"
          disabled={!result?.ok}
          onClick={() =>
            onNext({
              network: 'testnet',
              lightwalletdUrl: url.trim(),
              lightwalletdVerified: true,
            })
          }
        >
          Next: Wallet
        </Button>
      </div>
    </div>
  );
};