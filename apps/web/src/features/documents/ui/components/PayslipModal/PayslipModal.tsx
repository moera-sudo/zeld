// SPDX-License-Identifier: AGPL-3.0-or-later
// One payslip in detail with its fingerprint, which the payment carries in its note.
import React from 'react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { Loader } from '../../../../../shared/ui/Loader/Loader';
import { Modal } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { PayoutStatusBadge, TransferId } from '../../../../payouts';
import { usePayslip } from '../../hooks/useDocuments';
import s from './PayslipModal.module.css';

export const PayslipModal: React.FC<{ payoutId: string; onClose: () => void }> = ({
  payoutId,
  onClose,
}) => {
  const payslip = usePayslip(payoutId);

  return (
    <Modal open onClose={onClose} title="Payslip" size="md">
      <QueryState query={payslip} errorTitle="The payslip is not loaded" placeholder={<Loader />}>
        {(data) => (
          <div className={s.body}>
            <dl className={s.facts}>
              <dt>Period</dt>
              <dd>
                {formatDate(data.periodStart)} – {formatDate(data.periodEnd)}
              </dd>
              <dt>Salary</dt>
              <dd>{formatFiat(data.fiatAmount, data.currency)}</dd>
              <dt>Paid</dt>
              <dd>{formatCoins(data.amount, 8)} TAZ</dd>
              <dt>Status</dt>
              <dd>
                <PayoutStatusBadge status={data.payoutStatus} />
              </dd>
              <dt>Transfer</dt>
              <dd>
                <TransferId txid={data.txid} />
              </dd>
              <dt>Fingerprint</dt>
              <dd className={s.hash}>{data.sha256}</dd>
            </dl>
            {data.memoConsistent ? (
              <Notice tone="success">
                The payment note holds this fingerprint, so the payslip was not changed.
              </Notice>
            ) : (
              <Notice tone="warning">
                The payment note does not hold this fingerprint yet. Check it on the Zcash network
                after the payout is sent.
              </Notice>
            )}
          </div>
        )}
      </QueryState>
    </Modal>
  );
};
