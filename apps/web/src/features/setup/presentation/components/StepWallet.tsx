import React, { useState } from 'react';
import { Copy, Eye, EyeOff, KeyRound, PlusCircle } from 'lucide-react';
import { useContainer } from '../../../../app/di/ContainerContext';
import { Banner, Button, Input } from '../../../../shared/ui/primitives';
import { SetupDraft, WalletMode } from '../../domain/setupTypes';
import {
  SEED_CHECK_INDICES,
  validateImportSecret,
  verifySeedCheckWords,
} from '../../domain/setupValidation';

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

  // Проверка слов №3, №11, №19
  const [w3, setW3] = useState('');
  const [w11, setW11] = useState('');
  const [w19, setW19] = useState('');
  const [seedError, setSeedError] = useState<string | null>(null);

  // Режим импорта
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
        setSeedError('Сначала сгенерируйте кошелёк');
        return;
      }
      if (!verifySeedCheckWords(words, { w3, w11, w19 })) {
        setSeedError('Контрольные слова не совпадают. Сверьтесь с записанной фразой.');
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
      setImportError(check.reason ?? 'Неверный формат ключа');
      return;
    }
    onNext({
      walletMode: 'import',
      importSecret: importSecret.trim(),
      generatedWords: [],
      walletVerifiedWords: false,
    });
  };

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-white">3. Кошелёк компании</h2>
        <p className="text-sm text-gray-400">
          Создайте новый shielded-кошелёк или импортируйте существующий.
        </p>
      </div>

      {/* Переключатель режима */}
      <div className="grid grid-cols-2 gap-2 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-1">
        <button
          type="button"
          onClick={() => setMode('create')}
          className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-medium transition ${
            mode === 'create'
              ? 'bg-[#182235] text-white shadow'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          <PlusCircle className="h-4 w-4 text-emerald-400" />
          Создать новый
        </button>
        <button
          type="button"
          onClick={() => setMode('import')}
          className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-medium transition ${
            mode === 'import'
              ? 'bg-[#182235] text-white shadow'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          <KeyRound className="h-4 w-4 text-blue-400" />
          Импортировать
        </button>
      </div>

      {mode === 'create' ? (
        <div className="space-y-4">
          {words.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#273854] bg-[#0b111c]/60 p-6 text-center space-y-3">
              <p className="text-sm text-gray-300">
                Сервер сгенерирует 24 слова seed-фразы и сразу зашифрует spending key вашим
                паролем. После завершения мастера seed-фраза больше никогда не будет показана.
              </p>
              <Button type="button" loading={generating} onClick={handleGenerate}>
                Сгенерировать 24 слова
              </Button>
            </div>
          ) : (
            <>
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-200">
                  Запишите seed-фразу на бумаге (24 слова):
                </span>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    className="px-2.5 py-1 text-xs"
                    onClick={() => setRevealSeed((v) => !v)}
                  >
                    {revealSeed ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                    {revealSeed ? 'Скрыть' : 'Показать'}
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    className="px-2.5 py-1 text-xs"
                    onClick={handleCopySeed}
                  >
                    <Copy className="h-3.5 w-3.5" />
                    Копировать
                  </Button>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 rounded-xl border border-[#1f2d45] bg-[#0b111c] p-3 sm:grid-cols-4">
                {words.map((word, idx) => (
                  <div
                    key={idx}
                    className="flex items-center gap-1.5 rounded-lg bg-[#131c2e] px-2.5 py-1.5 text-xs"
                  >
                    <span className="w-5 text-gray-500">{idx + 1}.</span>
                    <span className="font-mono text-gray-100">
                      {revealSeed ? word : '•••••'}
                    </span>
                  </div>
                ))}
              </div>

              <div className="space-y-3 rounded-xl border border-[#1f2d45] bg-[#0e1522] p-4">
                <div className="text-sm font-medium text-white">
                  Проверка сохранения: введите слова №{SEED_CHECK_INDICES.join(', №')}
                </div>
                <div className="grid gap-3 sm:grid-cols-3">
                  <Input
                    label="Слово №3"
                    placeholder="слово #3"
                    value={w3}
                    onChange={(e) => {
                      setW3(e.target.value);
                      setSeedError(null);
                    }}
                  />
                  <Input
                    label="Слово №11"
                    placeholder="слово #11"
                    value={w11}
                    onChange={(e) => {
                      setW11(e.target.value);
                      setSeedError(null);
                    }}
                  />
                  <Input
                    label="Слово №19"
                    placeholder="слово #19"
                    value={w19}
                    onChange={(e) => {
                      setW19(e.target.value);
                      setSeedError(null);
                    }}
                  />
                </div>
                {seedError && <p className="text-xs text-rose-400">{seedError}</p>}
              </div>
            </>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <label className="block text-sm font-medium text-gray-200">
            Seed-фраза (24 слова через пробел) или Unified Spending Key
          </label>
          <textarea
            rows={4}
            value={importSecret}
            onChange={(e) => {
              setImportSecret(e.target.value);
              setImportError(null);
            }}
            placeholder="word1 word2 ... word24"
            className="w-full rounded-xl border border-[#25354f] bg-[#0b111c] p-3 font-mono text-sm text-white placeholder-gray-500 focus:border-emerald-500/70 focus:outline-none focus:ring-2 focus:ring-emerald-500/25"
          />
          {importError && <p className="text-xs text-rose-400">{importError}</p>}
          <Banner tone="warning">
            Ключ шифруется вашим паролем администратора и хранится только на этом сервере.
          </Banner>
        </div>
      )}

      <div className="flex justify-between pt-2">
        <Button type="button" variant="ghost" onClick={onBack}>
          Назад
        </Button>
        <Button type="button" onClick={handleContinue}>
          Далее: Валюта и расписание
        </Button>
      </div>
    </div>
  );
};