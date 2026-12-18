// SPDX-License-Identifier: AGPL-3.0-or-later
// Why something waits or failed, and who has to act. The API sends the same shape for states and errors.

export type Resolution =
  'wait' | 'top_up' | 'unlock_wallet' | 'check_server' | 'employee' | 'accountant';

export interface Problem {
  code: string;
  // **Important: the API text is never shown, the interface has its own plain texts
  message: string;
  resolution: Resolution;
}

// Who reads the text: the same problem is told differently to the accountant and the employee
export type Audience = 'accountant' | 'employee';
