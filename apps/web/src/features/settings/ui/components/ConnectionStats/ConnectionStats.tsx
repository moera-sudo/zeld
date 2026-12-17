// SPDX-License-Identifier: AGPL-3.0-or-later
// Live state of the wallet service and the Zcash network.
import React from 'react';
import { RefreshCw } from 'lucide-react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Loader } from '../../../../../shared/ui/Loader/Loader';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { useNetworkConnection } from '../../hooks/useSettings';
import s from './ConnectionStats.module.css';

const formatHeight = (height: number) => height.toLocaleString('en-US');

export const ConnectionStats: React.FC = () => {
  const { data, error, isFetching, refetch } = useNetworkConnection();

  if (!data && !error) return <Loader />;

  const isConnected = !error && data?.connected;
  return (
    <div className={s.wrap}>
      {error && (
        <Notice tone="error" title="Check failed">
          {getErrorMessage(error)}
        </Notice>
      )}
      {!error && data && !data.connected && (
        <Notice tone="error" title="No connection to the Zcash network">
          The wallet service works, but its lightwalletd server does not answer. Check the internet
          connection of the server.
        </Notice>
      )}
      {isConnected && (
        <Notice tone="success" title="Connection established">
          <span className={s.stats}>
            <span className={s.stat}>
              Network <b>{data.network}</b>
            </span>
            <span className={s.stat}>
              Block height <b>{formatHeight(data.chainHeight)}</b>
            </span>
            <span className={s.stat}>
              Scanned <b>{formatHeight(data.scannedHeight)}</b>
            </span>
            <span className={s.stat}>
              Synchronized <b>{data.synced ? 'yes' : 'in progress'}</b>
            </span>
          </span>
        </Notice>
      )}
      <Button variant="secondary" loading={isFetching} onClick={() => void refetch()}>
        {!isFetching && <RefreshCw size={18} />}
        Check again
      </Button>
    </div>
  );
};
