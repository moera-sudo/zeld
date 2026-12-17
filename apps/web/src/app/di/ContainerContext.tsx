// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { createContext, useContext } from 'react';
import { AppContainer, buildContainer } from './container';

const ContainerContext = createContext<AppContainer | null>(null);
const container = buildContainer();

export const ContainerProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <ContainerContext.Provider value={container}>{children}</ContainerContext.Provider>
);

export const useContainer = (): AppContainer => {
  const ctx = useContext(ContainerContext);
  if (!ctx) throw new Error('useContainer must be used inside ContainerProvider');
  return ctx;
};