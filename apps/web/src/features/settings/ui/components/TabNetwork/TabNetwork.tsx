// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Server } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { NetworkOption } from '../../../../../shared/ui/NetworkOption/NetworkOption';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { AdminSettings, NodeHealthCheck } from '../../../domain/settingsTypes';
import { useSettingsMutations } from '../../hooks/useSettings';
import s from './TabNetwork.module.css';

export const TabNetwork: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { settingsGateway } = useContainer();
  const { updateNetwork } = useSettingsMutations();

  const [url, setUrl] = useState(settings.lightwalletdUrl);
  const [checking, setChecking] = useState(false);
  const [checkRes, setCheckRes] = useState<NodeHealthCheck | null>(null);
  const [saved, setSaved] = useState(false);

  const handleCheck = async () => {
    setChecking(true);
    setCheckRes(null);
    try {
      const res = await settingsGateway.checkLightwalletd(url.trim());
      setCheckRes(res);
    } finally {
      setChecking(false);
    }
  };

  const handleSave = async () => {
    setSaved(false);
    await updateNetwork.mutateAsync(url.trim());
    setSaved(true);
  };

  return (
    <Card
      title="Zcash network and lightwalletd"
      description="Blockchain connection settings for scanning and sending."
    >
      <div className={s.options}>
        <NetworkOption
          name="Testnet (TAZ)"
          description="Safe test network for demos and debugging."
          selected
        />
        <NetworkOption
          name="Mainnet (ZEC)"
          description="Disabled until an external code audit is passed."
          locked
        />
      </div>

      <div className={s.urlRow}>
        <TextField
          label="lightwalletd address"
          value={url}
          onChange={(e) => {
            setUrl(e.target.value);
            setCheckRes(null);
            setSaved(false);
          }}
        />
        <Button variant="secondary" loading={checking} onClick={handleCheck} className={s.testBtn}>
          {!checking && <Server size={18} />}
          Test connection
        </Button>
      </div>

      {checkRes && !checkRes.ok && (
        <Notice tone="error" title="Node is not responding">
          {checkRes.error}
        </Notice>
      )}

      {checkRes?.ok && (
        <Notice tone="success" title="Node is responding">
          <span className={s.stats}>
            <span className={s.stat}>
              Network <b>{checkRes.chain}</b>
            </span>
            <span className={s.stat}>
              Response <b>{checkRes.latencyMs} ms</b>
            </span>
            <span className={s.stat}>
              Height <b>{checkRes.blockHeight.toLocaleString()}</b>
            </span>
          </span>
        </Notice>
      )}

      {saved && <Notice tone="success">lightwalletd address saved.</Notice>}

      <div className={s.footer}>
        <Button disabled={!checkRes?.ok} loading={updateNetwork.isPending} onClick={handleSave}>
          Save node
        </Button>
      </div>
    </Card>
  );
};
