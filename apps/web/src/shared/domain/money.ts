// SPDX-License-Identifier: AGPL-3.0-or-later
export type Zatoshi = bigint;

const ZAT_PER_COIN = 100_000_000n;

export function parseCoins(input: string): Zatoshi {
  const normalized = input.trim().replace(',', '.');
  if (!normalized) return 0n;
  const neg = normalized.startsWith('-');
  const clean = neg ? normalized.slice(1) : normalized;
  const [wholeStr = '0', fracStr = ''] = clean.split('.');
  const whole = BigInt(wholeStr || '0');
  const frac = BigInt((fracStr + '00000000').slice(0, 8));
  const total = whole * ZAT_PER_COIN + frac;
  return neg ? -total : total;
}

export function formatCoins(z: Zatoshi, decimals: 2 | 4 | 8 = 2): string {
  const neg = z < 0n;
  const abs = neg ? -z : z;
  const whole = abs / ZAT_PER_COIN;
  const fracFull = (abs % ZAT_PER_COIN).toString().padStart(8, '0');
  const frac = fracFull.slice(0, decimals);
  return `${neg ? '-' : ''}${whole},${frac}`;
}

export function zatoshiToUsd(z: Zatoshi, usdPerZec: number): string {
  const coins = Number(z) / 100_000_000;
  return (coins * usdPerZec).toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}