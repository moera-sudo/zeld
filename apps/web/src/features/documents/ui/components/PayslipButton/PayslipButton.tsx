// SPDX-License-Identifier: AGPL-3.0-or-later
// A small button that opens the payslip of a payout.
import React, { useState } from 'react';
import { FileText } from 'lucide-react';
import { Button } from '../../../../../shared/ui/Button/Button';
import { PayslipOwner } from '../../../domain/documentTypes';
import { PayslipModal } from '../PayslipModal/PayslipModal';

export const PayslipButton: React.FC<{ payoutId: string; owner: PayslipOwner }> = ({
  payoutId,
  owner,
}) => {
  const [open, setOpen] = useState(false);

  return (
    <>
      <Button variant="secondary" size="sm" onClick={() => setOpen(true)}>
        <FileText size={14} />
        Payslip
      </Button>
      {open && <PayslipModal payoutId={payoutId} owner={owner} onClose={() => setOpen(false)} />}
    </>
  );
};
