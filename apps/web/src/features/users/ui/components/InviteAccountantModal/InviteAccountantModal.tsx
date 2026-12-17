// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useEffect, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { Check, Copy, RefreshCw } from 'lucide-react';
import { Button } from '../../../../../shared/ui/Button/Button';
import { CountdownTimer } from '../../../../../shared/ui/CountdownTimer/CountdownTimer';
import { Modal, ModalFooter } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { StaffInviteLink } from '../../../domain/userTypes';
import { useUsersMutations } from '../../hooks/useUsers';
import s from './InviteAccountantModal.module.css';

export const InviteAccountantModal: React.FC<{
  open: boolean;
  initialInvite?: StaffInviteLink | null;
  onClose: () => void;
}> = ({ open, initialInvite = null, onClose }) => {
  const { createInvite, resetAccess } = useUsersMutations();
  const [name, setName] = useState('');
  const [invite, setInvite] = useState<StaffInviteLink | null>(initialInvite);
  const [expired, setExpired] = useState(false);
  const [copied, setCopied] = useState(false);

  // Sync on open for "Reset access"
  useEffect(() => {
    if (open) {
      setInvite(initialInvite);
      setExpired(false);
      setName('');
    }
  }, [open, initialInvite]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    const res = await createInvite.mutateAsync(name.trim());
    setInvite(res);
    setExpired(false);
  };

  const handleRegenerate = async () => {
    if (!invite) return;
    const res = await resetAccess.mutateAsync(invite.userId);
    setInvite(res);
    setExpired(false);
  };

  const handleCopy = async () => {
    if (!invite) return;
    await navigator.clipboard.writeText(invite.inviteUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={invite ? `Invitation: ${invite.name}` : 'Create accountant'}
      subtitle="The one-time link is valid for 5 minutes. The accountant sets their own login and password."
    >
      {!invite ? (
        <form onSubmit={handleCreate} className={s.stack}>
          <TextField
            label="Accountant name"
            placeholder="For example: Aigul Serikova"
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoFocus
          />
          <Notice tone="info">
            The accountant can prepare payrolls and invite employees but will not get access to the
            spending key (in separation-of-duties mode).
          </Notice>
          <ModalFooter>
            <Button variant="ghost" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={!name.trim()} loading={createInvite.isPending}>
              Create invitation link
            </Button>
          </ModalFooter>
        </form>
      ) : (
        <div className={s.stack}>
          <div className={s.qrPanel}>
            <div className={s.qr}>
              <QRCodeSVG value={invite.inviteUrl} size={156} />
            </div>
            <div className={s.expires}>
              <span>Link expires in:</span>
              <CountdownTimer expiresAtIso={invite.expiresAt} onExpire={() => setExpired(true)} />
            </div>
          </div>

          <div className={s.linkRow}>
            <input readOnly value={invite.inviteUrl} className={s.link} aria-label="Invitation link" />
            <Button variant="secondary" onClick={handleCopy}>
              {copied ? <Check size={16} className={s.copied} /> : <Copy size={16} />}
              {copied ? 'Copied' : 'Copy'}
            </Button>
          </div>

          {expired && <Notice tone="warning">The link has expired. Generate a new one.</Notice>}

          <ModalFooter align="between">
            <Button variant="secondary" loading={resetAccess.isPending} onClick={handleRegenerate}>
              {!resetAccess.isPending && <RefreshCw size={16} />}
              New link
            </Button>
            <Button onClick={onClose}>Done</Button>
          </ModalFooter>
        </div>
      )}
    </Modal>
  );
};
