// SPDX-License-Identifier: AGPL-3.0-or-later
// What the account feature needs from the API.
import {
  AccountHealth,
  CompanyAccount,
  PaymentRequest,
  TopUpAddress,
} from '../domain/accountTypes';

export interface AccountGateway {
  getAccount(): Promise<CompanyAccount>;
  getHealth(): Promise<AccountHealth>;
  getAddress(): Promise<TopUpAddress>;
  // Returns a ZIP-321 link with the amount and the memo
  createPaymentLink(request: PaymentRequest): Promise<string>;
  // !Critically dangerous: the wallet password, it only passes through and is never kept
  unlock(walletPassword: string): Promise<void>;
  lock(): Promise<void>;
}
