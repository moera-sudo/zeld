// SPDX-License-Identifier: AGPL-3.0-or-later
// Who reads the problems on this screen and which buttons the workspace offers for them.
import React, { createContext, useContext } from 'react';
import { Audience, Resolution } from '../../domain/problem';

export interface ProblemSettings {
  audience: Audience;
  // A button or a link per resolution, e.g. "Top up" that leads to the wallet page
  actions?: Partial<Record<Resolution, React.ReactNode>>;
}

export const ProblemSettingsContext = createContext<ProblemSettings>({ audience: 'accountant' });

export const useProblemSettings = (): ProblemSettings => useContext(ProblemSettingsContext);
