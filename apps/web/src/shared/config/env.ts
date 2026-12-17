// SPDX-License-Identifier: AGPL-3.0-or-later
export const env = {
  apiUrl: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1',
  useMock: import.meta.env.VITE_USE_MOCK !== 'false',
} as const;