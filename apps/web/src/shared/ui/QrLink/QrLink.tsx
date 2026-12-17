// SPDX-License-Identifier: AGPL-3.0-or-later
// QR code of a link with the link itself and a copy button.
import React, { useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { Check, Copy } from 'lucide-react';
import { canCopy, copyText } from '../../lib/clipboard';
import { Button } from '../Button/Button';
import s from './QrLink.module.css';

const COPIED_MESSAGE_MS = 1500;

export const QrLink: React.FC<{
  value: string;
  label: string;
  // Shown under the QR code, e.g. when the link expires
  caption?: React.ReactNode;
}> = ({ value, label, caption }) => {
  const [isCopied, setIsCopied] = useState(false);

  const copy = async () => {
    if (!(await copyText(value))) return;
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), COPIED_MESSAGE_MS);
  };

  return (
    <div className={s.wrap}>
      <div className={s.qrPanel}>
        <div className={s.qr}>
          <QRCodeSVG value={value} size={156} />
        </div>
        {caption}
      </div>
      <div className={s.linkRow}>
        <input readOnly value={value} className={s.link} aria-label={label} />
        {canCopy() && (
          <Button variant="secondary" onClick={() => void copy()}>
            {isCopied ? <Check size={16} className={s.copied} /> : <Copy size={16} />}
            {isCopied ? 'Copied' : 'Copy'}
          </Button>
        )}
      </div>
    </div>
  );
};
