// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useEffect, useState } from 'react';
import { Clock } from 'lucide-react';
import s from './CountdownTimer.module.css';

const secondsUntil = (iso: string) =>
  Math.max(0, Math.floor((new Date(iso).getTime() - Date.now()) / 1000));

export const CountdownTimer: React.FC<{
  expiresAtIso: string;
  onExpire?: () => void;
}> = ({ expiresAtIso, onExpire }) => {
  const [secLeft, setSecLeft] = useState(() => secondsUntil(expiresAtIso));

  useEffect(() => {
    setSecLeft(secondsUntil(expiresAtIso));

    const timer = setInterval(() => {
      const next = secondsUntil(expiresAtIso);
      setSecLeft(next);
      if (next === 0) {
        clearInterval(timer);
        onExpire?.();
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [expiresAtIso, onExpire]);

  const mins = String(Math.floor(secLeft / 60)).padStart(2, '0');
  const secs = String(secLeft % 60).padStart(2, '0');
  const tone = secLeft === 0 ? s.expired : secLeft < 60 ? s.soon : s.ok;

  return (
    <span className={`${s.timer} ${tone}`}>
      <Clock size={14} />
      {secLeft === 0 ? 'Expired' : `${mins}:${secs}`}
    </span>
  );
};
