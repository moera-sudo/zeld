// SPDX-License-Identifier: AGPL-3.0-or-later
import type { SetupStep } from './components/SetupStepper/SetupStepper';

export const SETUP_STEPS: SetupStep[] = [
  { id: 1, title: 'Company', caption: 'Name and admin account' },
  { id: 2, title: 'Network', caption: 'Testnet and lightwalletd' },
  { id: 3, title: 'Wallet', caption: 'Create or import' },
  { id: 4, title: 'Currency', caption: 'Rate and payday' },
  { id: 5, title: 'Backup', caption: 'Summary and key backup' },
];

export const SETUP_TOTAL_STEPS = SETUP_STEPS.length;
