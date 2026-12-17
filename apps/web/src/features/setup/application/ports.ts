// SPDX-License-Identifier: AGPL-3.0-or-later
import {
  CompleteSetupResult,
  GeneratedWalletPreview,
  LightwalletdCheckResult,
  SetupDraft,
} from '../domain/setupTypes';

export interface SetupGateway {
  checkLightwalletd(url: string): Promise<LightwalletdCheckResult>;
  generateWallet(): Promise<GeneratedWalletPreview>;
  completeSetup(draft: SetupDraft): Promise<CompleteSetupResult>;
  downloadBackup(password: string): Promise<Blob>;
}