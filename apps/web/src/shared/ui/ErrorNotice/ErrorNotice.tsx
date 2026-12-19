// SPDX-License-Identifier: AGPL-3.0-or-later
// A failed request in plain words; when someone has to act, it shows what to do like a problem.
import React from 'react';
import { AlertCircle } from 'lucide-react';
import { getErrorMessage, hasCode, toProblem } from '../../domain/errors';
import { HoverCard } from '../HoverCard/HoverCard';
import { Notice } from '../Notice/Notice';
import { ProblemNote } from '../ProblemNote/ProblemNote';
import s from './ErrorNotice.module.css';

export const ErrorNotice: React.FC<{
  error: unknown;
  // Only an icon that opens the message on hover or click, for table cells
  compact?: boolean;
}> = ({ error, compact = false }) => {
  // The user closed the password dialog on purpose, that is not an error
  if (!error || hasCode(error, 'password_confirmation_required')) return null;
  const problem = toProblem(error);
  const actionable = problem && problem.resolution !== 'check_server';

  if (compact) {
    if (actionable) return <ProblemNote compact problem={problem} />;
    const message = getErrorMessage(error);
    return (
      <HoverCard
        label={message}
        className={s.compact}
        trigger={<AlertCircle size={16} className={s.icon} />}
      >
        <div className={s.message}>
          <AlertCircle size={16} className={s.icon} />
          <span>{message}</span>
        </div>
      </HoverCard>
    );
  }

  return actionable ? (
    <Notice tone="warning">
      <ProblemNote problem={problem} />
    </Notice>
  ) : (
    <Notice tone="error">{getErrorMessage(error)}</Notice>
  );
};
