// SPDX-License-Identifier: AGPL-3.0-or-later
// Build-time settings of the web app.
export const env = {
  apiUrl: import.meta.env.VITE_API_URL ?? '/api',
} as const;
