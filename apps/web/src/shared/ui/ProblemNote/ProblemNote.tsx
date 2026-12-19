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
import { HoverCard } from '../HoverCard/HoverCard';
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
  // Only an icon that opens the note on hover or click, for table cells
  compact?: boolean;
}> = ({ problem, action, compact = false }) => {
  const { audience, actions } = useProblemSettings();
  const { icon: Icon, tone } = LOOKS[problem.resolution] ?? LOOKS.check_server;
  const resolve = action ?? actions?.[problem.resolution];
  const text = getProblemText(problem, audience);
  const note = (
    <div className={`${s.note} ${compact ? s.inCard : ''} ${s[tone]}`}>
      <Icon size={16} className={s.icon} />
      <span className={s.text}>{text}</span>
      {resolve && <span className={s.action}>{resolve}</span>}
    </div>
  );

  if (compact) {
    return (
      <HoverCard
        label={text}
        className={`${s.compact} ${s[tone]}`}
        trigger={<Icon size={16} className={s.icon} />}
      >
        {note}
      </HoverCard>
    );
  }
  return note;
};
