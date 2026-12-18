// SPDX-License-Identifier: AGPL-3.0-or-later
// Setup step 5: what has been saved and what the accountant must keep.
import React from 'react';
import { Check } from 'lucide-react';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { CompanySettings } from '../../../../settings';
import { SETUP_TOTAL_STEPS } from '../../setupSteps';
import { StepLayout } from '../StepLayout/StepLayout';
import s from './StepDone.module.css';

export const StepDone: React.FC<{
  settings: CompanySettings;
  login?: string;
  onFinish: () => void;
}> = ({ settings, login, onFinish }) => {
  const checklist = [
    `Company “${settings.companyName}” and accountant ${login ?? ''} created`,
    'Shielded testnet wallet encrypted with the wallet password',
    `Salaries in ${settings.currency}, payouts start on day ${settings.payoutDay} of every month`,
    `Time zone ${settings.timezone.replaceAll('_', ' ')}`,
    `Employees open ${settings.publicUrl ?? ''}`,
  ];

  return (
    <StepLayout
      step={5}
      total={SETUP_TOTAL_STEPS}
      title="The system is ready"
      primary={{ label: 'Open Zeld', onClick: onFinish }}
    >
      <ul className={s.checklist}>
        {checklist.map((item) => (
          <li key={item} className={s.checkItem}>
            <span className={s.checkIcon}>
              <Check size={14} />
            </span>
            {item}
          </li>
        ))}
      </ul>
      <Notice tone="warning" title="Keep the seed phrase and the wallet password">
        The seed phrase is the only backup: without it the money cannot be recovered if the server
        fails. The wallet password is needed after every restart of the server.
      </Notice>
    </StepLayout>
  );
};
