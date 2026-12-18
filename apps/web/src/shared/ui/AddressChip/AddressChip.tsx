// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Check, Copy } from 'lucide-react';
import { copyText } from '../../lib/clipboard';
import s from './AddressChip.module.css';

export const AddressChip: React.FC<{ address: string }> = ({ address }) => {
  const [copied, setCopied] = useState(false);

  const shortAddr =
    address.length > 18 ? `${address.slice(0, 10)}…${address.slice(-6)}` : address;

  const copy = async () => {
    if (!(await copyText(address))) return;
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <button type="button" onClick={copy} title={address} className={s.chip}>
      <span className={s.addr}>{shortAddr}</span>
      {copied ? <Check size={14} className={s.copied} /> : <Copy size={14} className={s.icon} />}
    </button>
  );
};
