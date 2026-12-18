// SPDX-License-Identifier: AGPL-3.0-or-later
// One payslip in detail with its fingerprint and a check against the payment on the Zcash network.
import React from 'react';
import { ScanSearch } from 'lucide-react';
import { formatCoins } from '../../../../../shared/domain/money';
import { formatDate, formatFiat } from '../../../../../shared/lib/format';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { Loader } from '../../../../../shared/ui/Loader/Loader';
import { Modal } from '../../../../../shared/ui/Modal/Modal';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { QueryState } from '../../../../../shared/ui/QueryState/QueryState';
import { PayoutStatusBadge, TransferId } from '../../../../payouts';
import { PayslipOwner } from '../../../domain/documentTypes';
import { useChainCheck, usePayslip } from '../../hooks/useDocuments';
import { ChainCheckResult } from '../ChainCheckResult/ChainCheckResult';
import s from './PayslipModal.module.css';

export const PayslipModal: React.FC<{
  payoutId: string;
  owner: PayslipOwner;
  onClose: () => void;
}> = ({ payoutId, owner, onClose }) => {
  const payslip = usePayslip(payoutId, owner);
  const check = useChainCheck(owner);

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
              <Notice tone="success">The payment note holds this fingerprint.</Notice>
            ) : (
              <Notice tone="warning">The payment note does not hold this fingerprint yet.</Notice>
            )}
            {check.data && <ChainCheckResult check={check.data} />}
            <ErrorNotice error={check.error} />
            <div className={s.actions}>
              <Button
                variant="secondary"
                loading={check.isPending}
                onClick={() => check.mutate(payoutId)}
              >
                {!check.isPending && <ScanSearch size={16} />}
                Check on the Zcash network
              </Button>
            </div>
          </div>
        )}
      </QueryState>
    </Modal>
  );
};
