// SPDX-License-Identifier: AGPL-3.0-or-later
import { env } from '../config/env';
import { DomainError } from '../domain/types';

export interface HttpClient {
  get<T>(path: string): Promise<T>;
  post<T>(path: string, body?: unknown): Promise<T>;
  postBlob(path: string, body?: unknown): Promise<Blob>;
}

export function createHttpClient(getToken: () => string | null): HttpClient {
  async function request<T>(path: string, init?: RequestInit): Promise<T> {
    const token = getToken();
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };

    const res = await fetch(`${env.apiUrl}${path}`, {
      ...init,
      headers: { ...headers, ...(init?.headers as Record<string, string>) },
    });

    if (!res.ok) {
      let errBody: { code?: string; detail?: string } = {};
      try {
        errBody = await res.json();
      } catch {
        // ignore JSON parse failure
      }
      throw new DomainError(
        errBody.code ?? `HTTP_${res.status}`,
        errBody.detail ?? `Request failed (${res.status})`,
      );
    }

    return res.json() as Promise<T>;
  }

  return {
    get: <T>(path: string) => request<T>(path, { method: 'GET' }),
    post: <T>(path: string, body?: unknown) =>
      request<T>(path, {
        method: 'POST',
        body: body !== undefined ? JSON.stringify(body) : undefined,
      }),
    postBlob: async (path: string, body?: unknown) => {
      const token = getToken();
      const res = await fetch(`${env.apiUrl}${path}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
      if (!res.ok) throw new DomainError(`HTTP_${res.status}`, 'File download failed');
      return res.blob();
    },
  };
}