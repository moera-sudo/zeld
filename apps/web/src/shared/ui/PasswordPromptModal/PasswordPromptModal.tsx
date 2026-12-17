// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useEffect, useState } from 'react';
import { Lock } from 'lucide-react';
import { Button } from '../Button/Button';
import { Modal, ModalFooter } from '../Modal/Modal';
import { Notice } from '../Notice/Notice';
import { TextField } from '../TextField/TextField';
import s from './PasswordPromptModal.module.css';

export const PasswordPromptModal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  actionSummary: string;
  confirmLabel?: string;
  onConfirm: (password: string) => Promise<void>;
}> = ({ open, onClose, title, actionSummary, confirmLabel = 'Confirm', onConfirm }) => {
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      // **Important: the password is wiped as soon as the dialog closes
      setPassword('');
      setError(null);
      setLoading(false);
    }
  }, [open]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!password) {
      setError('Enter the administrator password');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await onConfirm(password);
      setPassword('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Incorrect password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      subtitle="This action affects keys or sending funds"
      size="md"
    >
      <form onSubmit={handleSubmit} className={s.form} noValidate>
        <div className={s.summary}>{actionSummary}</div>

        {error && <Notice tone="error">{error}</Notice>}

        <TextField
          label="Spending key password"
          type="password"
          autoFocus
          placeholder="••••••••••••"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            setError(null);
          }}
          hint="The password is used in memory for this request only and is never stored."
        />

        <ModalFooter>
          <Button variant="ghost" onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button type="submit" loading={loading}>
            {!loading && <Lock size={16} />}
            {confirmLabel}
          </Button>
        </ModalFooter>
      </form>
    </Modal>
  );
};
