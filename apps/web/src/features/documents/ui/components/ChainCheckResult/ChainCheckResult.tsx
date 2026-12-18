// SPDX-License-Identifier: AGPL-3.0-or-later
// Result of comparing a payslip with the payment on the Zcash network.
import React from 'react';
import { CheckCircle2 } from 'lucide-react';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { ChainCheck } from '../../../domain/documentTypes';
import s from './ChainCheckResult.module.css';

export const ChainCheckResult: React.FC<{ check: ChainCheck }> = ({ check }) =>
  check.status === 'match' || !check.problem ? (
    <span className={s.match}>
      <CheckCircle2 size={16} /> Matches the payment on the Zcash network
    </span>
  ) : (
    <ProblemNote problem={check.problem} />
  );
