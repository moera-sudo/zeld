// SPDX-License-Identifier: AGPL-3.0-or-later
// What the employee cabinet needs from the API.
import { EmployeeProfile, MyPayout, PayoutAddress, ZnsBinding } from '../domain/employeeTypes';

export interface EmployeeGateway {
  getProfile(): Promise<EmployeeProfile>;
  // Null when no address has been added yet
  getAddress(): Promise<PayoutAddress | null>;
  // Sends a test transfer with a code in the memo, needs a recent password confirmation
  addAddress(address: string): Promise<PayoutAddress>;
  confirmAddress(code: string): Promise<PayoutAddress>;
  listPayouts(): Promise<MyPayout[]>;
  // Null when no name is linked
  getZns(): Promise<ZnsBinding | null>;
  // These three need a recent password confirmation. Linking sends a test transfer to the address of the name
  linkZns(name: string): Promise<ZnsBinding>;
  reverifyZns(): Promise<ZnsBinding>;
  unlinkZns(): Promise<void>;
}
