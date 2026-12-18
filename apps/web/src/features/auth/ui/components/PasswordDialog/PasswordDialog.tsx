// SPDX-License-Identifier: AGPL-3.0-or-later
// Asks for the login password before a sensitive action, then the action continues.
import React, { useEffect, useRef, useState } from 'react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { getErrorMessage, hasCode } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { PasswordField } from '../../../../../shared/ui/PasswordField/PasswordField';
import { closePasswordPrompt, usePasswordPromptStore } from '../../store/passwordPromptStore';
import s from './PasswordDialog.module.css';

const PasswordForm: React.FC = () => {
  const { authGateway } = useContainer();
  const [password, setPassword] = useState('');
  const [isChecking, setIsChecking] = useState(false);
  const [error, setError] = useState<string>();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!password) {
      setError('Enter your password');
      return;
    }
    setIsChecking(true);
    setError(undefined);
    try {
      await authGateway.confirmPassword(password);
      closePasswordPrompt(true);
    } catch (e) {
      // The session has ended, the router opens the sign-in page
      if (hasCode(e, 'unauthorized', 'session_expired')) closePasswordPrompt(false);
      setError(getErrorMessage(e));
      setIsChecking(false);
    }
  };

  return (
    <form className={s.form} onSubmit={handleSubmit} noValidate>
      <h2 className={s.title} id="password-dialog-title">
        Confirm your password
      </h2>
      <p className={s.text}>This action is sensitive. Enter your login password to continue.</p>
      <PasswordField
        label="Login password"
        autoComplete="current-password"
        autoFocus
        maxLength={128}
        value={password}
        error={error}
        onChange={(e) => {
          setPassword(e.target.value);
          setError(undefined);
        }}
      />
      <div className={s.actions}>
        <Button variant="secondary" onClick={() => closePasswordPrompt(false)}>
          Cancel
        </Button>
        <Button type="submit" loading={isChecking}>
          Confirm
        </Button>
      </div>
    </form>
  );
};

export const PasswordDialog: React.FC = () => {
  const isOpen = usePasswordPromptStore((state) => state.isOpen);
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (isOpen) dialog.current?.showModal();
  }, [isOpen]);

  // The form is removed on close, so the typed password does not stay in memory
  if (!isOpen) return null;
  return (
    <dialog
      ref={dialog}
      className={s.dialog}
      aria-labelledby="password-dialog-title"
      onClose={() => closePasswordPrompt(false)}
    >
      <PasswordForm />
    </dialog>
  );
};
