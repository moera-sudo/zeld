// SPDX-License-Identifier: AGPL-3.0-or-later
// A small card above the page, opened from a trigger by hover, focus or click, so tables keep their rows even.
import React, { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import s from './HoverCard.module.css';

// Time to move the pointer from the trigger to the card before it closes
const CLOSE_DELAY_MS = 150;
const GAP_PX = 8;
const EDGE_PX = 12;

interface Position {
  top: number;
  left: number;
}

export const HoverCard: React.FC<{
  // Text for screen readers, the trigger usually shows only an icon
  label: string;
  trigger: React.ReactNode;
  className?: string;
  children: React.ReactNode;
}> = ({ label, trigger, className = '', children }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [isPinned, setIsPinned] = useState(false);
  const [position, setPosition] = useState<Position | null>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const closeTimer = useRef<number | undefined>(undefined);
  const cardId = useId();

  const cancelClose = () => window.clearTimeout(closeTimer.current);
  const close = useCallback(() => {
    cancelClose();
    setIsOpen(false);
    setIsPinned(false);
    setPosition(null);
  }, []);
  const open = () => {
    cancelClose();
    setIsOpen(true);
  };
  const closeSoon = () => {
    if (isPinned) return;
    cancelClose();
    closeTimer.current = window.setTimeout(close, CLOSE_DELAY_MS);
  };

  // Below the trigger, or above it when the window ends, never past the window edges
  useLayoutEffect(() => {
    if (!isOpen || !triggerRef.current || !cardRef.current) return;
    const anchor = triggerRef.current.getBoundingClientRect();
    const card = cardRef.current.getBoundingClientRect();
    const maxLeft = window.innerWidth - card.width - EDGE_PX;
    const left = Math.max(
      EDGE_PX,
      Math.min(anchor.left + anchor.width / 2 - card.width / 2, maxLeft),
    );
    const below = anchor.bottom + GAP_PX;
    const fitsBelow = below + card.height <= window.innerHeight - EDGE_PX;
    setPosition({ left, top: fitsBelow ? below : anchor.top - card.height - GAP_PX });
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (!triggerRef.current?.contains(target) && !cardRef.current?.contains(target)) close();
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return;
      close();
      triggerRef.current?.focus();
    };
    // A fixed card would drift away from its row, so scrolling closes it
    const onScroll = (event: Event) => {
      if (!cardRef.current?.contains(event.target as Node)) close();
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    window.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', close);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('scroll', onScroll, true);
      window.removeEventListener('resize', close);
    };
  }, [isOpen, close]);

  useEffect(() => cancelClose, []);

  const togglePinned = () => {
    if (isPinned) {
      close();
      return;
    }
    open();
    setIsPinned(true);
  };

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className={`${s.trigger} ${className}`}
        aria-label={label}
        aria-expanded={isOpen}
        aria-controls={isOpen ? cardId : undefined}
        onClick={togglePinned}
        onMouseEnter={open}
        onMouseLeave={closeSoon}
        onFocus={open}
        onBlur={(event) => {
          if (!cardRef.current?.contains(event.relatedTarget as Node)) closeSoon();
        }}
      >
        {trigger}
      </button>
      {isOpen &&
        createPortal(
          <div
            ref={cardRef}
            id={cardId}
            role="dialog"
            aria-label={label}
            className={s.card}
            style={position ?? { top: 0, left: 0, visibility: 'hidden' }}
            onMouseEnter={open}
            onMouseLeave={closeSoon}
          >
            {children}
          </div>,
          document.body,
        )}
    </>
  );
};
