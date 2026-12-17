// SPDX-License-Identifier: AGPL-3.0-or-later
// The seed phrase of a new wallet, hidden on request.
import React from 'react';
import { Copy, Eye, EyeOff } from 'lucide-react';
import { Button } from '../Button/Button';
import s from './SeedGrid.module.css';

export const SeedGrid: React.FC<{
  words: string[];
  revealed: boolean;
  onToggleReveal: () => void;
  onCopy?: () => void;
}> = ({ words, revealed, onToggleReveal, onCopy }) => (
  <div className={s.wrap}>
    <div className={s.head}>
      <span className={s.caption}>Write the seed phrase down on paper ({words.length} words)</span>
      <div className={s.actions}>
        <Button variant="ghost" size="sm" onClick={onToggleReveal}>
          {revealed ? <EyeOff size={14} /> : <Eye size={14} />}
          {revealed ? 'Hide' : 'Show'}
        </Button>
        {onCopy && (
          <Button variant="secondary" size="sm" onClick={onCopy}>
            <Copy size={14} /> Copy
          </Button>
        )}
      </div>
    </div>
    <ol className={s.grid}>
      {words.map((word, idx) => (
        <li key={idx} className={s.word}>
          <span className={s.index}>{idx + 1}</span>
          <span className={s.value}>{revealed ? word : '•••••'}</span>
        </li>
      ))}
    </ol>
  </div>
);
