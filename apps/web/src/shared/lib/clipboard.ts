// SPDX-License-Identifier: AGPL-3.0-or-later
// Copying to the clipboard, which browsers allow only on HTTPS and localhost.
export const canCopy = (): boolean => typeof navigator !== 'undefined' && Boolean(navigator.clipboard);

export async function copyText(text: string): Promise<boolean> {
  if (!canCopy()) return false;
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
