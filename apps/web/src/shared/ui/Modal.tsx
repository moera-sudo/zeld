import React, { useEffect, useState } from 'react';
import { Lock, X } from 'lucide-react';
import { Banner, Button, Input } from './primitives';

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  maxWidthClass?: string;
  children: React.ReactNode;
}> = ({ open, onClose, title, subtitle, maxWidthClass = 'max-w-lg', children }) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div
        className={`w-full ${maxWidthClass} rounded-2xl border border-[#1f2d45] bg-[#111927] p-6 shadow-2xl`}
      >
        <div className="mb-4 flex items-start justify-between gap-4">
          <div>
            <h3 className="text-lg font-semibold text-white">{title}</h3>
            {subtitle && <p className="mt-0.5 text-xs text-gray-400">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-gray-400 hover:bg-[#182235] hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
};

export const PasswordPromptModal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  actionSummary: string;
  confirmLabel?: string;
  onConfirm: (password: string) => Promise<void>;
}> = ({
  open,
  onClose,
  title,
  actionSummary,
  confirmLabel = 'Подтвердить',
  onConfirm,
}) => {
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      // Пароль затирается сразу при закрытии окна
      setPassword('');
      setError(null);
      setLoading(false);
    }
  }, [open]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!password) {
      setError('Введите пароль администратора');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await onConfirm(password);
      setPassword('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Неверный пароль');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      subtitle="Действие затрагивает ключи или отправку средств"
      maxWidthClass="max-w-md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="rounded-xl border border-[#25354f] bg-[#0b111c] p-3.5 text-sm text-gray-200">
          {actionSummary}
        </div>

        {error && <Banner tone="error">{error}</Banner>}

        <Input
          label="Пароль от ключа трат"
          type="password"
          autoFocus
          placeholder="••••••••••••"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            setError(null);
          }}
          hint="Пароль используется только в памяти для этого запроса и нигде не сохраняется."
        />

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="ghost" onClick={onClose} disabled={loading}>
            Отмена
          </Button>
          <Button type="submit" loading={loading}>
            <Lock className="h-4 w-4" />
            {confirmLabel}
          </Button>
        </div>
      </form>
    </Modal>
  );
};