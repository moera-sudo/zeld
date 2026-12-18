// SPDX-License-Identifier: AGPL-3.0-or-later
// Downloads everything an auditor needs for one period as a ZIP. Zeld asks for the password first.
import React from 'react';
import { Archive } from 'lucide-react';
import { Button } from '../../../../../shared/ui/Button/Button';
import { ErrorNotice } from '../../../../../shared/ui/ErrorNotice/ErrorNotice';
import { useAuditPackage } from '../../hooks/useDocuments';

export const AuditPackageButton: React.FC<{ periodId: string; fileName: string }> = ({
  periodId,
  fileName,
}) => {
  const audit = useAuditPackage();

  return (
    <>
      <Button
        variant="secondary"
        loading={audit.isPending}
        onClick={() => audit.mutate({ periodId, fileName })}
      >
        {!audit.isPending && <Archive size={16} />} Audit package
      </Button>
      {audit.error && <ErrorNotice error={audit.error} />}
    </>
  );
};
