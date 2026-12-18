// SPDX-License-Identifier: AGPL-3.0-or-later
// Gives every ProblemNote of a workspace its reader and its buttons.
import React from 'react';
import { ProblemSettings, ProblemSettingsContext } from './problemSettings';

export const ProblemProvider: React.FC<{ value: ProblemSettings; children: React.ReactNode }> = ({
  value,
  children,
}) => <ProblemSettingsContext.Provider value={value}>{children}</ProblemSettingsContext.Provider>;
