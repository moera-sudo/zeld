// SPDX-License-Identifier: AGPL-3.0-or-later
// Dates and fiat amounts for people. The API gives ISO strings and decimal strings.
const LOCALE = 'en-US';

export const formatDate = (iso: string): string =>
  new Date(iso.length === 10 ? `${iso}T00:00:00` : iso).toLocaleDateString(LOCALE);

export const formatDateTime = (iso: string): string =>
  new Date(iso).toLocaleString(LOCALE, { dateStyle: 'medium', timeStyle: 'short' });

// The amount stays a string, so no precision is lost on the way
export const formatFiat = (amount: string, currency: string): string => {
  const [whole, fraction = ''] = amount.split('.');
  const grouped = Number(whole).toLocaleString(LOCALE);
  return `${grouped}.${fraction.padEnd(2, '0').slice(0, 2)} ${currency}`;
};
