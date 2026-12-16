import React, { useState } from 'react';
import { CheckCircle2, Lock, Server } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import { Badge, Banner, Button, Card, Input } from '../../../../shared/ui/primitives';
import { AdminSettings, NodeHealthCheck } from '../../domain/settingsTypes';
import { useSettingsMutations } from '../hooks/useSettings';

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
    <Card className="space-y-5">
      <div>
        <h3 className="text-base font-semibold text-white">Сеть Zcash и lightwalletd</h3>
        <p className="text-xs text-gray-400">Параметры подключения к блокчейну для сканирования и отправки.</p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border-2 border-emerald-500/50 bg-emerald-500/5 p-4">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">Testnet (TAZ)</span>
            <Badge tone="emerald">Активна</Badge>
          </div>
          <p className="mt-1 text-xs text-gray-400">Безопасная тестовая сеть для демонстрации и отладки.</p>
        </div>

        <div className="cursor-not-allowed rounded-xl border border-[#1f2d45] bg-[#0b111c]/60 p-4 opacity-60">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 font-semibold text-gray-300">
              <Lock className="h-3.5 w-3.5" /> Mainnet (ZEC)
            </span>
            <Badge tone="amber">Заблокирован</Badge>
          </div>
          <p className="mt-1 text-xs text-gray-400">Отключён до прохождения внешнего аудита кода.</p>
        </div>
      </div>

      <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
        <div className="flex-1">
          <Input
            label="Адрес lightwalletd"
            value={url}
            onChange={(e) => {
              setUrl(e.target.value);
              setCheckRes(null);
              setSaved(false);
            }}
          />
        </div>
        <Button type="button" variant="secondary" loading={checking} onClick={handleCheck}>
          <Server className="h-4 w-4" />
          Проверить соединение
        </Button>
      </div>

      {checkRes && !checkRes.ok && (
        <Banner tone="error" title="Узел не отвечает">
          {checkRes.error}
        </Banner>
      )}

      {checkRes?.ok && (
        <Banner tone="success" title="Узел отвечает">
          <div className="flex flex-wrap gap-4 pt-1">
            <span className="inline-flex items-center gap-1">
              <CheckCircle2 className="h-3.5 w-3.5" /> Сеть: <b>{checkRes.chain}</b>
            </span>
            <span>Время ответа: <b>{checkRes.latencyMs} мс</b></span>
            <span>Высота: <b>{checkRes.blockHeight.toLocaleString()}</b></span>
          </div>
        </Banner>
      )}

      {saved && <Banner tone="success">Адрес lightwalletd сохранён.</Banner>}

      <div className="flex justify-end">
        <Button
          type="button"
          disabled={!checkRes?.ok}
          loading={updateNetwork.isPending}
          onClick={handleSave}
        >
          Сохранить узел
        </Button>
      </div>
    </Card>
  );
};