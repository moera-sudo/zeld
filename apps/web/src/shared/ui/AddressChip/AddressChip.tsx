// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Check, Copy } from 'lucide-react';
import s from './AddressChip.module.css';

export const AddressChip: React.FC<{
  address: string;
  znsName?: string;
}> = ({ address, znsName }) => {
  const [copied, setCopied] = useState(false);

  const shortAddr =
    address.length > 18 ? `${address.slice(0, 10)}…${address.slice(-6)}` : address;

  const copy = async () => {
    await navigator.clipboard.writeText(address);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <button type="button" onClick={copy} title="Copy full address" className={s.chip}>
      {znsName ? (
        <>
          <span className={s.zns}>{znsName}</span>
          <span className={s.addrMuted}>({shortAddr})</span>
        </>
      ) : (
        <span className={s.addr}>{shortAddr}</span>
      )}
      {copied ? <Check size={14} className={s.copied} /> : <Copy size={14} className={s.icon} />}
    </button>
  );
};
