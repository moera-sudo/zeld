// SPDX-License-Identifier: AGPL-3.0-or-later
// Connects the HTTP client, which needs a password confirmation, with the dialog that asks for it.
import { create } from 'zustand';

interface PasswordPromptState {
  isOpen: boolean;
}

export const usePasswordPromptStore = create<PasswordPromptState>(() => ({ isOpen: false }));

let activePrompt: Promise<boolean> | null = null;
let resolvePrompt: ((isConfirmed: boolean) => void) | null = null;

// Parallel requests wait for the same dialog
export function askToConfirmPassword(): Promise<boolean> {
  activePrompt ??= new Promise((resolve) => {
    resolvePrompt = resolve;
    usePasswordPromptStore.setState({ isOpen: true });
  });
  return activePrompt;
}

export function closePasswordPrompt(isConfirmed: boolean): void {
  resolvePrompt?.(isConfirmed);
  activePrompt = null;
  resolvePrompt = null;
  usePasswordPromptStore.setState({ isOpen: false });
}
