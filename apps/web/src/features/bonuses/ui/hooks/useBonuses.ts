// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the bonuses.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { accountKeys } from '../../../account';
import { payoutsKeys } from '../../../payouts';

export const bonusesKeys = { all: ['bonuses'] as const };

export const useBonuses = () => {
  const { bonusesGateway } = useContainer();
  return useQuery({ queryKey: bonusesKeys.all, queryFn: bonusesGateway.listBonuses });
};

export const useBonusActions = () => {
  const { bonusesGateway } = useContainer();
  const queryClient = useQueryClient();
  // A paid bonus becomes a payout and waits for money like any other
  const onSettled = () =>
    Promise.all(
      [bonusesKeys.all, payoutsKeys.all, accountKeys.all].map((queryKey) =>
        queryClient.invalidateQueries({ queryKey }),
      ),
    );

  return {
    create: useMutation({ mutationFn: bonusesGateway.createBonus, onSettled }),
    pay: useMutation({ mutationFn: bonusesGateway.payBonus, onSettled }),
    cancel: useMutation({ mutationFn: bonusesGateway.cancelBonus, onSettled }),
  };
};
