// SPDX-License-Identifier: AGPL-3.0-or-later
// A reason why something waits or failed, in plain words, with what to do about it.
import React from 'react';
import {
  AlertCircle,
  Clock,
  LucideIcon,
  ServerCrash,
  TriangleAlert,
  UserRound,
} from 'lucide-react';
import { Problem, Resolution } from '../../domain/problem';
import { getProblemText } from '../../domain/problemTexts';
import { useProblemSettings } from './problemSettings';
import s from './ProblemNote.module.css';

interface Look {
  icon: LucideIcon;
  tone: 'muted' | 'warning' | 'danger' | 'info';
}

const LOOKS: Record<Resolution, Look> = {
  wait: { icon: Clock, tone: 'muted' },
  top_up: { icon: TriangleAlert, tone: 'warning' },
  unlock_wallet: { icon: TriangleAlert, tone: 'warning' },
  check_server: { icon: ServerCrash, tone: 'danger' },
  employee: { icon: UserRound, tone: 'info' },
  accountant: { icon: AlertCircle, tone: 'warning' },
};

export const ProblemNote: React.FC<{
  problem: Problem;
  // Overrides the button of the workspace, e.g. a link to the employee
  action?: React.ReactNode;
}> = ({ problem, action }) => {
  const { audience, actions } = useProblemSettings();
  const { icon: Icon, tone } = LOOKS[problem.resolution] ?? LOOKS.check_server;
  const resolve = action ?? actions?.[problem.resolution];

  return (
    <div className={`${s.note} ${s[tone]}`}>
      <Icon size={16} className={s.icon} />
      <span className={s.text}>{getProblemText(problem, audience)}</span>
      {resolve && <span className={s.action}>{resolve}</span>}
    </div>
  );
};
