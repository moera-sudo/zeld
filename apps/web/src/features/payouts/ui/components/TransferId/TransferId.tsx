// SPDX-License-Identifier: AGPL-3.0-or-later
// Short number of a Zcash transfer, the full one on hover.
import React from 'react';
import s from './TransferId.module.css';

export const TransferId: React.FC<{ txid: string | null }> = ({ txid }) =>
  txid ? (
    <span className={s.id} title={txid}>
      {txid.slice(0, 8)}…{txid.slice(-6)}
    </span>
  ) : (
    <span className={s.none}>—</span>
  );
