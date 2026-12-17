// SPDX-License-Identifier: AGPL-3.0-or-later
// What the employee cabinet needs from the API.
import { EmployeeProfile, PayoutAddress } from '../domain/employeeTypes';

export interface EmployeeGateway {
  getProfile(): Promise<EmployeeProfile>;
  // Null when no address has been added yet
  getAddress(): Promise<PayoutAddress | null>;
  // Sends a test transfer with a code in the memo, needs a recent password confirmation
  addAddress(address: string): Promise<PayoutAddress>;
  confirmAddress(code: string): Promise<PayoutAddress>;
}
