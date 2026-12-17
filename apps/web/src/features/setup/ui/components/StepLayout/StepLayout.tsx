// SPDX-License-Identifier: AGPL-3.0-or-later
// Common frame of a wizard step: header, content and buttons.
import React from 'react';
import { Button } from '../../../../../shared/ui/Button/Button';
import s from './StepLayout.module.css';

export interface StepPrimaryAction {
  label: string;
  onClick?: () => void;
  type?: 'button' | 'submit';
  disabled?: boolean;
  loading?: boolean;
}

interface StepLayoutProps {
  step: number;
  total: number;
  title: string;
  description?: string;
  onBack?: () => void;
  backDisabled?: boolean;
  primary: StepPrimaryAction;
  onSubmit?: (e: React.FormEvent<HTMLFormElement>) => void;
  children: React.ReactNode;
}

export const StepLayout: React.FC<StepLayoutProps> = ({
  step,
  total,
  title,
  description,
  onBack,
  backDisabled,
  primary,
  onSubmit,
  children,
}) => {
  const content = (
    <>
      <header className={s.header}>
        <div className={s.meta}>
          <span className={s.eyebrow}>
            Step {step} of {total}
          </span>
          <div
            className={s.progress}
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={total}
            aria-valuenow={step}
          >
            <span className={s.progressFill} style={{ width: `${(step / total) * 100}%` }} />
          </div>
        </div>
        <h2 className={s.title}>{title}</h2>
        {description && <p className={s.description}>{description}</p>}
      </header>

      <div className={s.body}>{children}</div>

      <footer className={s.footer}>
        {onBack ? (
          <Button variant="secondary" onClick={onBack} disabled={backDisabled}>
            Back
          </Button>
        ) : (
          <span />
        )}
        <Button
          type={primary.type ?? 'button'}
          onClick={primary.onClick}
          disabled={primary.disabled}
          loading={primary.loading}
        >
          {primary.label}
        </Button>
      </footer>
    </>
  );

  return onSubmit ? (
    <form className={s.step} onSubmit={onSubmit} noValidate>
      {content}
    </form>
  ) : (
    <div className={s.step}>{content}</div>
  );
};
