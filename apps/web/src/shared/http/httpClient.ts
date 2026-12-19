// SPDX-License-Identifier: AGPL-3.0-or-later
import { env } from '../config/env';
import { Resolution } from '../domain/problem';
import { DomainError } from '../domain/types';

export interface RequestOptions {
  // Overrides the current token, null sends none. Such a request never renews the session
  token?: string | null;
}

export interface HttpClient {
  get<T>(path: string, options?: RequestOptions): Promise<T>;
  post<T>(path: string, body?: unknown, options?: RequestOptions): Promise<T>;
  patch<T>(path: string, body: unknown, options?: RequestOptions): Promise<T>;
  put<T>(path: string, body: unknown, options?: RequestOptions): Promise<T>;
  delete<T>(path: string, options?: RequestOptions): Promise<T>;
  // A file answer, e.g. an Excel export, that needs the access token like any other request
  getBlob(path: string, options?: RequestOptions): Promise<Blob>;
}

type ResponseReader = (response: Response) => Promise<unknown>;

const readJson: ResponseReader = (response) =>
  response.status === 204 ? Promise.resolve(undefined) : response.json();
const readBlob: ResponseReader = (response) => response.blob();

export interface HttpClientHooks {
  getToken: () => string | null;
  // Gives a new access token or throws when the session cannot be continued
  renewToken: () => Promise<string>;
  // Asks for the password, false when the user cancels
  confirmPassword: () => Promise<boolean>;
}

interface ErrorBody {
  code: string;
  message: string;
  resolution?: Resolution;
  fields?: { field: string; message: string }[];
}

function isErrorBody(body: unknown): body is ErrorBody {
  return typeof body === 'object' && body !== null && 'code' in body && 'message' in body;
}

async function readError(response: Response): Promise<DomainError> {
  const body: unknown = await response.json().catch(() => null);
  if (!isErrorBody(body)) {
    // The answer came from a proxy, so the API itself is not running
    return new DomainError('server_unavailable', 'The Zeld server is not responding', {
      status: response.status,
    });
  }
  const fields = body.fields?.map(({ field, message }) => [
    // "body.words.3" belongs to the form field "words"
    field.split('.')[1] ?? field,
    message.replace(/^Value error, /, ''),
  ]);
  return new DomainError(body.code, body.message, {
    status: response.status,
    fields: fields && Object.fromEntries(fields),
    retryAfterSeconds: Number(response.headers.get('Retry-After')) || undefined,
    resolution: body.resolution,
  });
}

async function send<T>(
  method: string,
  path: string,
  body: unknown,
  token: string | null,
  read: ResponseReader,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(`${env.apiUrl}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: 'include',
      cache: 'no-store',
    });
  } catch {
    throw new DomainError('network_error', 'Cannot reach the Zeld server. Check your connection.');
  }
  if (!response.ok) throw await readError(response);
  return (await read(response)) as T;
}

export function createHttpClient(hooks: HttpClientHooks): HttpClient {
  async function request<T>(
    method: string,
    path: string,
    body: unknown,
    options: RequestOptions = {},
    read: ResponseReader = readJson,
  ): Promise<T> {
    if (options.token !== undefined) return send<T>(method, path, body, options.token, read);

    let token = hooks.getToken();
    let isRenewed = false;
    let isConfirmed = false;
    for (;;) {
      try {
        return await send<T>(method, path, body, token, read);
      } catch (error) {
        if (!(error instanceof DomainError)) throw error;
        if (error.code === 'unauthorized' && !isRenewed) {
          isRenewed = true;
          const current = hooks.getToken();
          // Another request may have renewed the token already
          token = current && current !== token ? current : await hooks.renewToken();
        } else if (error.code === 'password_confirmation_required' && !isConfirmed) {
          isConfirmed = true;
          if (!(await hooks.confirmPassword())) throw error;
          token = hooks.getToken();
        } else {
          throw error;
        }
      }
    }
  }

  return {
    get: (path, options) => request('GET', path, undefined, options),
    post: (path, body, options) => request('POST', path, body, options),
    patch: (path, body, options) => request('PATCH', path, body, options),
    put: (path, body, options) => request('PUT', path, body, options),
    delete: (path, options) => request('DELETE', path, undefined, options),
    getBlob: (path, options) => request<Blob>('GET', path, undefined, options, readBlob),
  };
}
