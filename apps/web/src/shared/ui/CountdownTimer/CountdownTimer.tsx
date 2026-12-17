// SPDX-License-Identifier: AGPL-3.0-or-later
// Time left until a moment from the server, e.g. when a link or a code expires.
import React, { useEffect, useRef, useState } from 'react';
import { Clock } from 'lucide-react';
import s from './CountdownTimer.module.css';

const TICK_MS = 1000;

const secondsUntil = (iso: string, now: number) =>
  Math.max(0, Math.floor((new Date(iso).getTime() - now) / 1000));

export const CountdownTimer: React.FC<{
  expiresAtIso: string;
  onExpire?: () => void;
}> = ({ expiresAtIso, onExpire }) => {
  const [now, setNow] = useState(() => Date.now());
  // The latest callback is called without restarting the timer
  const onExpireRef = useRef(onExpire);
  useEffect(() => {
    onExpireRef.current = onExpire;
  });

  const secLeft = secondsUntil(expiresAtIso, now);

  useEffect(() => {
    if (secLeft === 0) {
      onExpireRef.current?.();
      return;
    }
    const timer = setTimeout(() => setNow(Date.now()), TICK_MS);
    return () => clearTimeout(timer);
  }, [secLeft]);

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
