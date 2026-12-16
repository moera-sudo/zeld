import React, { useEffect, useState } from 'react';
import { Check, Clock, Copy } from 'lucide-react';
import { Zatoshi, formatCoins, zatoshiToUsd } from '../domain/money';

export const TazAmount: React.FC<{
  amount: Zatoshi;
  usdPerZec?: number;
  decimals?: 2 | 4 | 8;
  className?: string;
}> = ({ amount, usdPerZec, decimals = 2, className = '' }) => (
  <span className={`inline-flex items-baseline gap-1.5 font-mono ${className}`}>
    <span className="font-semibold text-white">{formatCoins(amount, decimals)} TAZ</span>
    {usdPerZec !== undefined && (
      <span className="text-xs text-gray-400">≈ ${zatoshiToUsd(amount, usdPerZec)}</span>
    )}
  </span>
);

export const AddressChip: React.FC<{
  address: string;
  znsName?: string;
}> = ({ address, znsName }) => {
  const [copied, setCopied] = useState(false);

  const shortAddr =
    address.length > 18 ? `${address.slice(0, 10)}…${address.slice(-6)}` : address;

  const copy = async () => {
    await navigator.clipboard.writeText(address);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <button
      type="button"
      onClick={copy}
      title={`Скопировать: ${address}`}
      className="inline-flex items-center gap-1.5 rounded-lg border border-[#25354f] bg-[#0b111c] px-2.5 py-1 text-xs text-gray-200 transition hover:border-emerald-500/40"
    >
      {znsName ? (
        <>
          <span className="font-medium text-emerald-300">{znsName}</span>
          <span className="font-mono text-gray-500">({shortAddr})</span>
        </>
      ) : (
        <span className="font-mono">{shortAddr}</span>
      )}
      {copied ? (
        <Check className="h-3.5 w-3.5 text-emerald-400" />
      ) : (
        <Copy className="h-3.5 w-3.5 text-gray-400" />
      )}
    </button>
  );
};

export const CountdownTimer: React.FC<{
  expiresAtIso: string;
  onExpire?: () => void;
}> = ({ expiresAtIso, onExpire }) => {
  const [secLeft, setSecLeft] = useState(() =>
    Math.max(0, Math.floor((new Date(expiresAtIso).getTime() - Date.now()) / 1000)),
  );

  useEffect(() => {
    const calc = () =>
      Math.max(0, Math.floor((new Date(expiresAtIso).getTime() - Date.now()) / 1000));
    setSecLeft(calc());

    const timer = setInterval(() => {
      const next = calc();
      setSecLeft(next);
      if (next === 0) {
        clearInterval(timer);
        onExpire?.();
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [expiresAtIso, onExpire]);

  const mins = String(Math.floor(secLeft / 60)).padStart(2, '0');
  const secs = String(secLeft % 60).padStart(2, '0');

  return (
    <span
      className={`inline-flex items-center gap-1 font-mono text-xs font-medium ${
        secLeft === 0 ? 'text-rose-400' : secLeft < 60 ? 'text-amber-400' : 'text-emerald-300'
      }`}
    >
      <Clock className="h-3.5 w-3.5" />
      {secLeft === 0 ? 'Истекла' : `${mins}:${secs}`}
    </span>
  );
};