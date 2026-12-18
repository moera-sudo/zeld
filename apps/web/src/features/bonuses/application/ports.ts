// SPDX-License-Identifier: AGPL-3.0-or-later
// What the bonuses feature needs from the API.
import { Bonus, NewBonus, PaidBonus } from '../domain/bonusTypes';

export interface BonusesGateway {
  listBonuses(): Promise<Bonus[]>;
  createBonus(bonus: NewBonus): Promise<Bonus>;
  // Needs a recent password confirmation
  payBonus(bonusId: string): Promise<PaidBonus>;
  cancelBonus(bonusId: string): Promise<Bonus>;
}
