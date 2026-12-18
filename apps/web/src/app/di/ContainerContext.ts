// SPDX-License-Identifier: AGPL-3.0-or-later
// Access to the container. Only its type is imported, so features can use it without a cycle.
import { createContext, useContext } from 'react';
import type { AppContainer } from './container';

export const ContainerContext = createContext<AppContainer | null>(null);

export const useContainer = (): AppContainer => {
  const container = useContext(ContainerContext);
  if (!container) throw new Error('useContainer must be used inside ContainerProvider');
  return container;
};
