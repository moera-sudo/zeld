// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useEffect } from 'react';
import { X } from 'lucide-react';
import s from './Modal.module.css';

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  size?: 'md' | 'lg';
  children: React.ReactNode;
}> = ({ open, onClose, title, subtitle, size = 'lg', children }) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className={s.backdrop}>
      <div className={`${s.window} ${s[size]}`} role="dialog" aria-modal="true" aria-label={title}>
        <header className={s.header}>
          <div className={s.heading}>
            <h3 className={s.title}>{title}</h3>
            {subtitle && <p className={s.subtitle}>{subtitle}</p>}
          </div>
          <button type="button" onClick={onClose} className={s.close} aria-label="Close">
            <X size={18} />
          </button>
        </header>
        <div className={s.body}>{children}</div>
      </div>
    </div>
  );
};

export const ModalFooter: React.FC<{
  align?: 'end' | 'between';
  children: React.ReactNode;
}> = ({ align = 'end', children }) => (
  <footer className={`${s.footer} ${align === 'between' ? s.between : ''}`}>{children}</footer>
);
