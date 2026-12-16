import React, { useState } from 'react';
import { Copy, Eye, EyeOff, KeyRound, PlusCircle, ShieldAlert } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import {
  SEED_CHECK_INDICES,
  validateImportSecret,
  verifySeedCheckWords,
} from '../../../../shared/domain/security';
import { PasswordPromptModal } from '../../../../shared/ui/Modal';
import { Banner, Button, Card, Input } from '../../../../shared/ui/primitives';
import { AddressChip, TazAmount } from '../../../../shared/ui/ZcashWidgets';
import { AdminSettings } from '../../domain/settingsTypes';
import { useSettingsMutations } from '../hooks/useSettings';

export const TabWallet: React.FC<{ settings: AdminSettings }> = ({ settings }) => {
  const { settingsGateway } = useContainer();
  const { rotateWallet } = useSettingsMutations();

  const [showReplace, setShowReplace] = useState(false);
  const [mode, setMode] = useState<'create' | 'import'>('create');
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
        setFormErr('Сначала сгенерируйте новую seed-фразу');
        return;
      }
      if (!verifySeedCheckWords(words, { w3, w11, w19 })) {
        setFormErr('Контрольные слова №3, №11 или №19 не совпадают');
        return;
      }
    } else {
      const check = validateImportSecret(importSecret);
      if (!check.valid) {
        setFormErr(check.reason ?? 'Неверный ключ');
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
    setSuccessMsg('Кошелёк компании обновлён и зашифрован вашим паролем.');
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-white">Текущий shielded-кошелёк</h3>
            <p className="text-xs text-gray-400">
              Seed-фраза после создания не хранится в открытом виде и больше не показывается.
            </p>
          </div>
          <TazAmount
            amount={settings.shieldedBalance}
            usdPerZec={settings.usdPerZec}
            className="text-lg"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-4">
          <div>
            <div className="mb-1 text-xs text-gray-400">Unified-адрес для пополнений</div>
            <AddressChip address={settings.walletAddress} znsName={settings.znsName} />
          </div>
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              setShowReplace((v) => !v);
              setSuccessMsg(null);
            }}
          >
            {showReplace ? 'Скрыть замену кошелька' : 'Создать или импортировать новый'}
          </Button>
        </div>

        {successMsg && <Banner tone="success">{successMsg}</Banner>}
      </Card>

      {showReplace && (
        <Card className="space-y-4 border-amber-500/30">
          <Banner tone="warning" title="Замена кошелька компании">
            Убедитесь, что сделали резервную копию текущего кошелька или вывели с него средства
            до замены ключа.
          </Banner>

          <div className="grid grid-cols-2 gap-2 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-1">
            <button
              type="button"
              onClick={() => setMode('create')}
              className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-medium ${
                mode === 'create' ? 'bg-[#182235] text-white' : 'text-gray-400'
              }`}
            >
              <PlusCircle className="h-4 w-4 text-emerald-400" /> Создать (24 слова)
            </button>
            <button
              type="button"
              onClick={() => setMode('import')}
              className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-medium ${
                mode === 'import' ? 'bg-[#182235] text-white' : 'text-gray-400'
              }`}
            >
              <KeyRound className="h-4 w-4 text-blue-400" /> Импортировать
            </button>
          </div>

          {mode === 'create' ? (
            <div className="space-y-4">
              {words.length === 0 ? (
                <Button type="button" loading={generating} onClick={handleGenerate}>
                  Сгенерировать 24 слова
                </Button>
              ) : (
                <>
                  <div className="flex justify-end gap-2">
                    <Button
                      type="button"
                      variant="ghost"
                      className="text-xs"
                      onClick={() => setReveal((v) => !v)}
                    >
                      {reveal ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                      {reveal ? 'Скрыть' : 'Показать'}
                    </Button>
                    <Button
                      type="button"
                      variant="secondary"
                      className="text-xs"
                      onClick={() => navigator.clipboard.writeText(words.join(' '))}
                    >
                      <Copy className="h-3.5 w-3.5" /> Копировать
                    </Button>
                  </div>

                  <div className="grid grid-cols-3 gap-2 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3 sm:grid-cols-4">
                    {words.map((w, i) => (
                      <div key={i} className="rounded bg-[#131c2e] px-2 py-1 text-xs">
                        <span className="mr-1.5 text-gray-500">{i + 1}.</span>
                        <span className="font-mono text-gray-100">{reveal ? w : '•••••'}</span>
                      </div>
                    ))}
                  </div>

                  <div className="grid gap-3 sm:grid-cols-3">
                    <Input
                      label={`Слово №${SEED_CHECK_INDICES[0]}`}
                      value={w3}
                      onChange={(e) => setW3(e.target.value)}
                    />
                    <Input
                      label={`Слово №${SEED_CHECK_INDICES[1]}`}
                      value={w11}
                      onChange={(e) => setW11(e.target.value)}
                    />
                    <Input
                      label={`Слово №${SEED_CHECK_INDICES[2]}`}
                      value={w19}
                      onChange={(e) => setW19(e.target.value)}
                    />
                  </div>
                </>
              )}
            </div>
          ) : (
            <textarea
              rows={4}
              value={importSecret}
              onChange={(e) => setImportSecret(e.target.value)}
              placeholder="Вставьте 24 слова seed-фразы или spending key..."
              className="w-full rounded-xl border border-[#25354f] bg-[#0b111c] p-3 font-mono text-sm text-white focus:border-emerald-500/70 focus:outline-none"
            />
          )}

          {formErr && <Banner tone="error">{formErr}</Banner>}

          <div className="flex justify-end">
            <Button type="button" variant="danger" onClick={handlePrepareRotate}>
              <ShieldAlert className="h-4 w-4" />
              Применить новый кошелёк
            </Button>
          </div>
        </Card>
      )}

      <PasswordPromptModal
        open={promptOpen}
        onClose={() => setPromptOpen(false)}
        title="Подтверждение замены кошелька"
        actionSummary={`Заменить текущий кошелёк компании (${settings.znsName ?? settings.walletAddress.slice(0, 12)}) на новый ключ.`}
        confirmLabel="Зашифровать и сохранить"
        onConfirm={handleConfirmRotate}
      />
    </div>
  );
};