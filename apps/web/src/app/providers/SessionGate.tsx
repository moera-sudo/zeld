// SPDX-License-Identifier: AGPL-3.0-or-later
// Restores the session after a reload before any page is shown.
import React, { useCallback, useEffect, useState } from 'react';
import { getErrorMessage } from '../../shared/domain/errors';
import { Button } from '../../shared/ui/Button/Button';
import { Loader } from '../../shared/ui/Loader/Loader';
import { MessageCard } from '../../shared/ui/MessageCard/MessageCard';
import { Notice } from '../../shared/ui/Notice/Notice';
import { useContainer } from '../di/ContainerContext';
import { PublicCanvas } from '../layouts/PublicLayout/PublicLayout';

export const SessionGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { session } = useContainer();
  const [status, setStatus] = useState<'loading' | 'ready' | 'failed'>('loading');
  const [errorMessage, setErrorMessage] = useState('');

  const restore = useCallback(
    () =>
      session.restore().then(
        () => setStatus('ready'),
        (error) => {
          setErrorMessage(getErrorMessage(error));
          setStatus('failed');
        },
      ),
    [session],
  );

  useEffect(() => {
    void restore();
  }, [restore]);

  if (status === 'ready') return <>{children}</>;
  return (
    <PublicCanvas>
      {status === 'loading' ? (
        <Loader />
      ) : (
        <MessageCard title="Zeld is not available">
          <Notice tone="error">{errorMessage}</Notice>
          <Button
            onClick={() => {
              setStatus('loading');
              void restore();
            }}
          >
            Try again
          </Button>
        </MessageCard>
      )}
    </PublicCanvas>
  );
};
