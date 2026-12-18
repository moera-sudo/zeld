// SPDX-License-Identifier: AGPL-3.0-or-later
// A failed request in plain words; when someone has to act, it shows what to do like a problem.
import React from 'react';
import { getErrorMessage, hasCode, toProblem } from '../../domain/errors';
import { Notice } from '../Notice/Notice';
import { ProblemNote } from '../ProblemNote/ProblemNote';

export const ErrorNotice: React.FC<{ error: unknown }> = ({ error }) => {
  // The user closed the password dialog on purpose, that is not an error
  if (!error || hasCode(error, 'password_confirmation_required')) return null;
  const problem = toProblem(error);
  return problem && problem.resolution !== 'check_server' ? (
    <Notice tone="warning">
      <ProblemNote problem={problem} />
    </Notice>
  ) : (
    <Notice tone="error">{getErrorMessage(error)}</Notice>
  );
};
