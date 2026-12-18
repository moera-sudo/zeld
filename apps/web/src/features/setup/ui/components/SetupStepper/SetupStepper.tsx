// SPDX-License-Identifier: AGPL-3.0-or-later
// Progress of the wizard.
import React from 'react';
import { Check } from 'lucide-react';
import s from './SetupStepper.module.css';

export interface SetupStep {
  id: number;
  title: string;
  caption: string;
}

export const SetupStepper: React.FC<{ steps: SetupStep[]; currentStep: number }> = ({
  steps,
  currentStep,
}) => (
  <nav aria-label="Setup progress">
    <ol className={s.list}>
      {steps.map((step) => {
        const state =
          step.id < currentStep ? 'done' : step.id === currentStep ? 'active' : 'upcoming';
        return (
          <li
            key={step.id}
            className={`${s.item} ${s[state]}`}
            aria-current={state === 'active' ? 'step' : undefined}
          >
            <span className={s.circle}>{state === 'done' ? <Check size={16} /> : step.id}</span>
            <span className={s.text}>
              <span className={s.title}>{step.title}</span>
              <span className={s.caption}>{step.caption}</span>
            </span>
          </li>
        );
      })}
    </ol>
  </nav>
);
