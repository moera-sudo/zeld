// SPDX-License-Identifier: AGPL-3.0-or-later
// Why payouts do not go out right now and how much money they wait for.
import React from 'react';
import { formatCoins } from '../../../../../shared/domain/money';
import { Card } from '../../../../../shared/ui/Card/Card';
import { ProblemNote } from '../../../../../shared/ui/ProblemNote/ProblemNote';
import { AccountHealth } from '../../../domain/accountTypes';
import s from './HealthCard.module.css';

const payouts = (count: number) => (count === 1 ? '1 payout' : `${count} payouts`);

export const HealthCard: React.FC<{ health: AccountHealth }> = ({ health }) => {
  if (health.ok && health.waitingPayouts === 0) return null;

  return (
    <Card title={health.ok ? 'Payouts on their way' : 'Payouts need attention'}>
      <div className={s.body}>
        {health.problems.map((problem) => (
          <ProblemNote key={problem.code} problem={problem} />
        ))}
        <div className={s.facts}>
          {health.waitingPayouts > 0 && (
            <span>
              {payouts(health.waitingPayouts)} waiting · {formatCoins(health.waitingAmount, 4)} TAZ
            </span>
          )}
          {health.shortfall > 0n && (
            <span className={s.shortfall}>Not enough: {formatCoins(health.shortfall, 4)} TAZ</span>
          )}
        </div>
      </div>
    </Card>
  );
};
