// SPDX-License-Identifier: AGPL-3.0-or-later
// Life of the session: sign-in, restoring after a reload, renewal and sign-out.
import { hasCode } from '../../../shared/domain/errors';
import { DomainError } from '../../../shared/domain/types';
import { LoginCredentials } from '../domain/authRules';
import { AuthGateway, SessionStore } from './ports';

const PARALLEL_REFRESH_DELAY_MS = 300;

export interface Session {
  signIn(credentials: LoginCredentials): Promise<void>;
  // Opens a session with a token that another endpoint has returned
  open(accessToken: string): Promise<void>;
  renew(): Promise<string>;
  // False when nobody is signed in, throws when the server is unavailable
  restore(): Promise<boolean>;
  signOut(): Promise<void>;
}

export function createSession(gateway: AuthGateway, store: SessionStore): Session {
  let activeRenewal: Promise<string> | null = null;

  async function open(accessToken: string): Promise<void> {
    store.save(await gateway.getMe(accessToken), accessToken);
  }

  async function refreshToken(): Promise<string> {
    try {
      return await gateway.refresh();
    } catch (error) {
      if (!hasCode(error, 'session_expired')) throw error;
      // Another tab may have replaced the cookie a moment ago, then the second try succeeds
      await new Promise((resolve) => setTimeout(resolve, PARALLEL_REFRESH_DELAY_MS));
      return gateway.refresh();
    }
  }

  async function renewOnce(): Promise<string> {
    try {
      const accessToken = await refreshToken();
      const user = await gateway.getMe(accessToken);
      const previousUser = store.getUser();
      if (previousUser && previousUser.id !== user.id) {
        // **Important: another tab signed in as someone else, the old request must not continue
        throw new DomainError('session_expired', 'Another user has signed in', { status: 401 });
      }
      store.save(user, accessToken);
      return accessToken;
    } catch (error) {
      // A network failure is not the end of the session
      if (error instanceof DomainError && error.status === 401) store.clear();
      throw error;
    }
  }

  function renew(): Promise<string> {
    // Parallel requests share one renewal, a repeated refresh token would look like a theft
    activeRenewal ??= renewOnce().finally(() => {
      activeRenewal = null;
    });
    return activeRenewal;
  }

  return {
    open,
    renew,
    signIn: async ({ login, password }) => {
      await open(await gateway.login({ login: login.trim(), password }));
    },
    restore: async () => {
      try {
        await renew();
        return true;
      } catch (error) {
        if (error instanceof DomainError && error.status === 401) return false;
        throw error;
      }
    },
    signOut: async () => {
      // When it fails the cookie is still valid, so the session stays open
      await gateway.logout();
      store.clear();
    },
  };
}
