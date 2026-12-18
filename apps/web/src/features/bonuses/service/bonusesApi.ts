// SPDX-License-Identifier: AGPL-3.0-or-later
// Bonus endpoints of the Zeld API.
import { Problem } from '../../../shared/domain/problem';
import { Currency } from '../../../shared/domain/types';
import { HttpClient } from '../../../shared/http/httpClient';
import { BonusesGateway } from '../application/ports';
import { Bonus, BonusStatus } from '../domain/bonusTypes';

interface BonusDto {
  id: string;
  employee_id: string;
  amount: string;
  currency: Currency;
  reason: string | null;
  status: BonusStatus;
  created_at: string;
}

const BONUSES = '/bonuses';

const toBonus = (dto: BonusDto): Bonus => ({
  id: dto.id,
  employeeId: dto.employee_id,
  amount: dto.amount,
  currency: dto.currency,
  reason: dto.reason,
  status: dto.status,
  createdAt: dto.created_at,
});

export const bonusesApi = (http: HttpClient): BonusesGateway => ({
  listBonuses: async () => (await http.get<BonusDto[]>(BONUSES)).map(toBonus),

  createBonus: async ({ employeeId, amount, currency, reason }) =>
    toBonus(
      await http.post<BonusDto>(BONUSES, {
        employee_id: employeeId,
        // **Important: a string, the API refuses a JSON number for money
        amount,
        currency,
        reason: reason || null,
      }),
    ),

  payBonus: async (bonusId) => {
    const dto = await http.post<{ bonus: BonusDto; payout: { problem: Problem | null } }>(
      `${BONUSES}/${bonusId}/pay`,
    );
    return { bonus: toBonus(dto.bonus), payoutProblem: dto.payout.problem };
  },

  cancelBonus: async (bonusId) =>
    toBonus(await http.post<BonusDto>(`${BONUSES}/${bonusId}/cancel`)),
});
