// SPDX-License-Identifier: AGPL-3.0-or-later
// Saves a file that the page received or built, e.g. an export or a signed document.

export function saveBlob(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = fileName;
  // Some browsers, e.g. Safari, need the link in the page to start the download
  link.style.display = 'none';
  document.body.appendChild(link);
  link.click();
  link.remove();
  // Revoked at once, Safari and Firefox may cancel the download that just started
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

export function saveJson(data: unknown, fileName: string): void {
  saveBlob(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }), fileName);
}
