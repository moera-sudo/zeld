// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextArea } from '../../../../../shared/ui/TextArea/TextArea';
import s from './ReturnPeriodModal.module.css';

export const ReturnPeriodModal: React.FC<{
  open: boolean;
  periodTitle: string;
  onClose: () => void;
  onSubmit: (comment: string) => Promise<void>;
}> = ({ open, periodTitle, onClose, onSubmit }) => {
  const [comment, setComment] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await onSubmit(comment);
      setComment('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Return payroll to the accountant" subtitle={periodTitle}>
      <form onSubmit={handleSubmit} className={s.form}>
        {error && <Notice tone="error">{error}</Notice>}
        <TextArea
          label="Comment for the accountant"
          rows={4}
          value={comment}
          onChange={(e) => {
            setComment(e.target.value);
            setError(null);
          }}
          placeholder="For example: check Timur's salary and recalculate with today's rate..."
        />
        <ModalFooter>
          <Button variant="ghost" onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button type="submit" variant="danger" loading={loading}>
            Return for revision
          </Button>
        </ModalFooter>
      </form>
    </Modal>
  );
};
