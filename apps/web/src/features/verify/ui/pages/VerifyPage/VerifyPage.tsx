// SPDX-License-Identifier: AGPL-3.0-or-later
// Public page for a bank: upload an income certificate and see whether it is authentic.
import React, { useState } from 'react';
import { getErrorMessage, hasCode } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { AuthCard, AuthField, AuthForm } from '../../../../auth';
import { parseCertificateFile } from '../../../domain/verifyTypes';
import { VerificationResult } from '../../components/VerificationResult/VerificationResult';
import { useVerifyCertificate } from '../../hooks/useVerify';

const NOT_A_CERTIFICATE =
  'This file is not a Zeld certificate. Choose the .json file you got from the employee.';

export const VerifyPage: React.FC = () => {
  const verify = useVerifyCertificate();
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);

  const check = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return setFileError('Choose the certificate file');
    const document = parseCertificateFile(await file.text());
    if (!document) return setFileError(NOT_A_CERTIFICATE);
    setFileError(null);
    verify.mutate(document);
  };

  const startOver = () => {
    verify.reset();
    setFile(null);
  };

  // A file that is not a certificate fails the API validation
  const requestError = hasCode(verify.error, 'validation_error')
    ? NOT_A_CERTIFICATE
    : verify.error && getErrorMessage(verify.error);

  return (
    <AuthCard
      title="Check a certificate"
      subtitle="Upload the income certificate the employee gave you. Zeld checks the company signature and the payment on the Zcash network."
    >
      {verify.data ? (
        <>
          <VerificationResult result={verify.data} />
          <Button variant="secondary" onClick={startOver}>
            Check another file
          </Button>
        </>
      ) : (
        <AuthForm
          submitLabel="Check certificate"
          isSubmitting={verify.isPending}
          error={requestError}
          onSubmit={(e) => void check(e)}
        >
          <AuthField
            label="Certificate file"
            name="certificate"
            type="file"
            accept=".json,application/json"
            error={fileError ?? undefined}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </AuthForm>
      )}
    </AuthCard>
  );
};
