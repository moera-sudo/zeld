// SPDX-License-Identifier: AGPL-3.0-or-later
// The verdict on a certificate, each check in plain words and the income it confirms.
import React from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { ProblemProvider } from '../../../../../shared/ui/ProblemNote/ProblemProvider';
import { ChainCheckResult } from '../../../../documents';
import { Verification, VerificationChecks, VerificationStatus } from '../../../domain/verifyTypes';
import s from './VerificationResult.module.css';

const VERDICTS: Record<
  VerificationStatus,
  { tone: 'success' | 'warning' | 'error'; title: string; text: string }
> = {
  valid: {
    tone: 'success',
    title: 'Authentic',
    text: 'The certificate was signed by the company and has not been changed.',
  },
  expired: {
    tone: 'warning',
    title: 'Expired',
    text: 'The certificate is authentic, but it is no longer valid. Ask the employee for a new one.',
  },
  unknown_key: {
    tone: 'warning',
    title: 'Unknown company',
    text: 'The signature does not belong to the company that runs this Zeld.',
  },
  invalid: {
    tone: 'error',
    title: 'Forged or damaged',
    text: 'The file was changed after signing or it is not a Zeld certificate. Do not trust it.',
  },
};

const CHECKS: { key: keyof VerificationChecks; label: string }[] = [
  { key: 'format', label: 'The file is a Zeld certificate' },
  { key: 'hash', label: 'The content has not been changed' },
  { key: 'signature', label: 'The company signature is correct' },
  { key: 'knownKey', label: 'The company is known to this Zeld' },
  { key: 'notExpired', label: 'The certificate is still valid' },
];

export const VerificationResult: React.FC<{ result: Verification }> = ({ result }) => {
  const verdict = VERDICTS[result.status];
  const { income } = result;

  return (
    <div className={s.result}>
      <Notice tone={verdict.tone} title={verdict.title}>
        {verdict.text}
      </Notice>

      <ul className={s.checks}>
        {CHECKS.map(({ key, label }) => (
          <li key={key} className={result.checks[key] ? s.passed : s.failed}>
            {result.checks[key] ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
            {label}
          </li>
        ))}
      </ul>

      {income && (
        <dl className={s.facts}>
          {result.issuer && (
            <>
              <dt>Company</dt>
              <dd>{result.issuer}</dd>
            </>
          )}
          <dt>Employee</dt>
          <dd>{income.employeeName}</dd>
          <dt>Period</dt>
          <dd>
            {formatDate(income.periodStart)} – {formatDate(income.periodEnd)}
          </dd>
          <dt>Salary</dt>
          <dd>{formatFiat(income.fiatAmount, income.currency)}</dd>
          <dt>Paid</dt>
          <dd>{formatCoins(income.amountZatoshi, 8)} TAZ</dd>
          <dt>Issued</dt>
          <dd>{formatDate(income.issuedAt)}</dd>
        </dl>
      )}

      {result.chain && (
        // The bank reads the texts written for people outside the company
        <ProblemProvider value={{ audience: 'employee' }}>
          <ChainCheckResult check={result.chain} />
        </ProblemProvider>
      )}
    </div>
  );
};
