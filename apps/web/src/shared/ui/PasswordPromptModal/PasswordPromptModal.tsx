// SPDX-License-Identifier: AGPL-3.0-or-later
// Modal that asks for a password for one action and forgets it right after.
import React, { useState } from 'react';
import { Lock } from 'lucide-react';
import { getErrorMessage } from '../../domain/errors';
import { Button } from '../Button/Button';
import { Modal, ModalFooter } from '../Modal/Modal';
import { Notice } from '../Notice/Notice';
import { PasswordField } from '../PasswordField/PasswordField';
import s from './PasswordPromptModal.module.css';

interface PasswordPromptProps {
  title: string;
  summary: string;
  label: string;
  hint?: string;
  confirmLabel?: string;
  onConfirm: (password: string) => Promise<void>;
  onClose: () => void;
}

const PasswordPromptForm: React.FC<PasswordPromptProps> = ({
  summary,
  label,
  hint,
  confirmLabel = 'Confirm',
  onConfirm,
  onClose,
}) => {
  const [password, setPassword] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!password) {
      setError('Enter the password');
      return;
    }
    setIsSending(true);
    setError(null);
    try {
      await onConfirm(password);
      onClose();
    } catch (err) {
      setError(getErrorMessage(err));
      setIsSending(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className={s.form} noValidate>
      <div className={s.summary}>{summary}</div>
      {error && <Notice tone="error">{error}</Notice>}
      <PasswordField
        label={label}
        autoFocus
        autoComplete="current-password"
        maxLength={128}
        value={password}
        hint={hint}
        onChange={(e) => {
          setPassword(e.target.value);
          setError(null);
        }}
      />
      <ModalFooter>
        <Button variant="ghost" onClick={onClose} disabled={isSending}>
          Cancel
        </Button>
        <Button type="submit" loading={isSending}>
          {!isSending && <Lock size={16} />}
          {confirmLabel}
        </Button>
      </ModalFooter>
    </form>
  );
};

export const PasswordPromptModal: React.FC<PasswordPromptProps & { open: boolean }> = ({
  open,
  ...props
}) => (
  <Modal open={open} onClose={props.onClose} title={props.title} size="md">
    {/* **Important: the form unmounts on close, so the typed password does not stay in memory */}
    <PasswordPromptForm {...props} />
  </Modal>
);
