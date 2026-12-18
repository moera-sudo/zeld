// SPDX-License-Identifier: AGPL-3.0-or-later
// Password input of the auth pages with a button that shows the typed text.
import React, { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import { AuthField } from '../AuthField/AuthField';
import s from './AuthPasswordField.module.css';

export const AuthPasswordField = React.forwardRef<
  HTMLInputElement,
  Omit<React.ComponentProps<typeof AuthField>, 'type' | 'rightSlot'>
>((props, ref) => {
  const [isVisible, setIsVisible] = useState(false);

  return (
    <AuthField
      ref={ref}
      {...props}
      type={isVisible ? 'text' : 'password'}
      rightSlot={
        <button
          type="button"
          className={s.eye}
          onClick={() => setIsVisible((value) => !value)}
          aria-label={isVisible ? 'Hide password' : 'Show password'}
        >
          {isVisible ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      }
    />
  );
});
AuthPasswordField.displayName = 'AuthPasswordField';
