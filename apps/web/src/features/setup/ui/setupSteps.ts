// SPDX-License-Identifier: AGPL-3.0-or-later
// Screens of the wizard shown in the stepper.
import type { SetupStep } from './components/SetupStepper/SetupStepper';

export const SETUP_STEPS: SetupStep[] = [
  { id: 1, title: 'Company', caption: 'Company and accountant' },
  { id: 2, title: 'Network', caption: 'Connection to testnet' },
  { id: 3, title: 'Wallet', caption: 'Create or import' },
  { id: 4, title: 'Payouts', caption: 'Address and payout day' },
  { id: 5, title: 'Done', caption: 'Summary' },
];

export const SETUP_TOTAL_STEPS = SETUP_STEPS.length;
