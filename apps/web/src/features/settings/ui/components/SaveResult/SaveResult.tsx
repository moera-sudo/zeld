// SPDX-License-Identifier: AGPL-3.0-or-later
// Tells whether the settings have been saved.
import React from 'react';
import { getErrorMessage } from '../../../../../shared/domain/errors';
import { Notice } from '../../../../../shared/ui/Notice/Notice';

export const SaveResult: React.FC<{ error: unknown; isSaved: boolean }> = ({ error, isSaved }) => {
  if (error) {
    return (
      <Notice tone="error" title="Settings are not saved">
        {getErrorMessage(error)}
      </Notice>
    );
  }
  return isSaved ? <Notice tone="success">Settings are saved.</Notice> : null;
};
