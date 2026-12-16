import React, { useState } from 'react';
import { Modal } from '../../../../shared/ui/Modal';
import { Banner, Button } from '../../../../shared/ui/primitives';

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
      setError(err instanceof Error ? err.message : 'Ошибка отправки');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Вернуть ведомость бухгалтеру"
      subtitle={periodTitle}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Banner tone="error">{error}</Banner>}
        <div className="space-y-1.5">
          <label className="block text-sm font-medium text-gray-200">
            Комментарий для бухгалтера
          </label>
          <textarea
            rows={4}
            value={comment}
            onChange={(e) => {
              setComment(e.target.value);
              setError(null);
            }}
            placeholder="Например: проверьте оклад Тимура и пересчитайте курс на сегодня..."
            className="w-full rounded-xl border border-[#25354f] bg-[#0b111c] p-3 text-sm text-white placeholder-gray-500 focus:border-emerald-500/70 focus:outline-none"
          />
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose} disabled={loading}>
            Отмена
          </Button>
          <Button type="submit" variant="danger" loading={loading}>
            Вернуть на доработку
          </Button>
        </div>
      </form>
    </Modal>
  );
};