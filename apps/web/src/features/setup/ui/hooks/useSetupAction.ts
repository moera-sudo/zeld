// SPDX-License-Identifier: AGPL-3.0-or-later
// Runs one action of the wizard and then asks the server which step is open.
import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { setupKeys } from './useSetupStatus';

export interface SetupAction {
  isRunning: boolean;
  error: unknown;
  run: (action: () => Promise<void>) => Promise<void>;
  clearError: () => void;
}

export const useSetupAction = (): SetupAction => {
  const queryClient = useQueryClient();
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<unknown>(null);

  // Not useMutation: it would keep passwords and the seed phrase in its cache
  const run = async (action: () => Promise<void>) => {
    setIsRunning(true);
    setError(null);
    try {
      await action();
    } catch (e) {
      setError(e);
    }
    // After a failure too: the server may have done the work although the answer was lost
    await queryClient.invalidateQueries({ queryKey: setupKeys.status });
    setIsRunning(false);
  };

  return { isRunning, error, run, clearError: () => setError(null) };
};
