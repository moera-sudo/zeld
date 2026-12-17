// SPDX-License-Identifier: AGPL-3.0-or-later
// One Zcash network in the wizard.
import React from 'react';
import { Check, Lock } from 'lucide-react';
import s from './NetworkOption.module.css';

export const NetworkOption: React.FC<{
  name: string;
  description: string;
  selected?: boolean;
  locked?: boolean;
}> = ({ name, description, selected = false, locked = false }) => (
  <div
    className={`${s.option} ${selected ? s.selected : ''} ${locked ? s.locked : ''}`}
    aria-disabled={locked || undefined}
  >
    <div className={s.head}>
      <span className={s.name}>
        {locked && <Lock size={14} />}
        {name}
      </span>
      {selected && (
        <span className={s.check} aria-label="Selected">
          <Check size={14} />
        </span>
      )}
      {locked && <span className={s.chip}>Locked</span>}
    </div>
    <p className={s.description}>{description}</p>
  </div>
);
