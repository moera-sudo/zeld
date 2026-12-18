// SPDX-License-Identifier: AGPL-3.0-or-later
// Common parts of the create and import forms.
import type React from 'react';
import { getFieldError } from '../../../../../shared/domain/errors';

export interface WalletFormProps {
  tabs: React.ReactNode;
  isSaving: boolean;
  error: unknown;
  onBack?: () => void;
}

export function getWalletPasswordError(error: unknown): string | undefined {
  return getFieldError(error, 'password', 'same_password');
}
