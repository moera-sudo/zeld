// SPDX-License-Identifier: AGPL-3.0-or-later
// Whether the navigation is expanded, remembered between visits.
import { useState } from 'react';

const STORAGE_KEY = 'zeld.sidebar';

const readExpanded = (): boolean => {
  try {
    return localStorage.getItem(STORAGE_KEY) !== 'collapsed';
  } catch {
    return true;
  }
};

export const useSidebarState = () => {
  const [isExpanded, setIsExpanded] = useState(readExpanded);

  const toggle = () =>
    setIsExpanded((current) => {
      const next = !current;
      try {
        localStorage.setItem(STORAGE_KEY, next ? 'expanded' : 'collapsed');
      } catch {
        // Private mode may forbid storage, the choice then lasts only for this page
      }
      return next;
    });

  return { isExpanded, toggle };
};
