// SPDX-License-Identifier: AGPL-3.0-or-later
// Builds the container once and gives it to the app.
import React from 'react';
import { buildContainer } from './container';
import { ContainerContext } from './ContainerContext';

const container = buildContainer();

export const ContainerProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <ContainerContext.Provider value={container}>{children}</ContainerContext.Provider>
);
