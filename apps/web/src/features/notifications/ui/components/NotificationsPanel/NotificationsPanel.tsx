// SPDX-License-Identifier: AGPL-3.0-or-later
// Whether Zeld can message the accountant in Telegram, and a test message.
import React from 'react';
import { Send } from 'lucide-react';
import { Badge } from '../../../../../shared/ui/Badge/Badge';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Card } from '../../../../../shared/ui/Card/Card';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { useNotificationsState, useTestNotification } from '../../hooks/useNotifications';
import s from './NotificationsPanel.module.css';

export const NotificationsPanel: React.FC = () => {
  const state = useNotificationsState();
  const test = useTestNotification();

  return (
    <QueryState query={state} errorTitle="Notifications are not loaded">
      {({ configured }) => (
        <Card
          title="Telegram"
          description="Zeld writes when payouts stop, for example when money runs out or the wallet is locked."
          actions={
            <Badge tone={configured ? 'success' : 'neutral'}>
              {configured ? 'Set up' : 'Not set up'}
            </Badge>
          }
        >
          <div className={s.body}>
            {configured ? (
              <div>
                <Button variant="secondary" loading={test.isPending} onClick={() => test.mutate()}>
                  {!test.isPending && <Send size={16} />} Send test message
                </Button>
              </div>
            ) : (
              <Notice tone="info">
                Telegram is set up on the server by the person who installed Zeld.
              </Notice>
            )}
            {test.data === true && <Notice tone="success">The message was delivered.</Notice>}
            {test.data === false && (
              <Notice tone="warning">
                The message was not delivered. Ask the person who installed Zeld to check the
                Telegram settings.
              </Notice>
            )}
            <ErrorNotice error={test.error} />
          </div>
        </Card>
      )}
    </QueryState>
  );
};
