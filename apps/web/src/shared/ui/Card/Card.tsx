// SPDX-License-Identifier: AGPL-3.0-or-later
import React from 'react';
import s from './Card.module.css';

export interface CardProps extends Omit<React.HTMLAttributes<HTMLElement>, 'title'> {
  title?: React.ReactNode;
  description?: React.ReactNode;
  actions?: React.ReactNode;
  flush?: boolean;
}

export const Card: React.FC<CardProps> = ({
  title,
  description,
  actions,
  flush = false,
  className = '',
  children,
  ...props
}) => {
  const hasHeader = Boolean(title || description || actions);

  return (
    <section
      className={[s.card, flush ? s.flush : '', className].filter(Boolean).join(' ')}
      {...props}
    >
      {hasHeader && (
        <header className={s.header}>
          <div className={s.heading}>
            {title && <h3 className={s.title}>{title}</h3>}
            {description && <p className={s.description}>{description}</p>}
          </div>
          {actions && <div className={s.actions}>{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
};
