// SPDX-License-Identifier: AGPL-3.0-or-later
// Asks for several words of the seed phrase to prove that it is written down.
import React from 'react';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { SEED_CHECK_POSITIONS } from '../../../domain/setupRules';
import { SeedWords } from '../../../domain/setupTypes';
import s from './SeedCheck.module.css';

export const SeedCheck: React.FC<{
  words: SeedWords;
  error?: string;
  onChange: (words: SeedWords) => void;
}> = ({ words, error, onChange }) => (
  <div className={s.check}>
    <span className={s.title}>
      Backup check: enter words #{SEED_CHECK_POSITIONS.join(', #')}
    </span>
    <div className={s.row}>
      {SEED_CHECK_POSITIONS.map((position) => (
        <TextField
          key={position}
          label={`Word #${position}`}
          placeholder={`word #${position}`}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          maxLength={16}
          value={words[position] ?? ''}
          onChange={(e) => onChange({ ...words, [position]: e.target.value })}
        />
      ))}
    </div>
    {error && (
      <span className={s.error} role="alert">
        {error}
      </span>
    )}
  </div>
);
