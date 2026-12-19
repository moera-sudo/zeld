// SPDX-License-Identifier: AGPL-3.0-or-later
// Public page for a bank: upload an income certificate and see whether it is authentic.
import React, { useState } from 'react';
import { getErrorMessage, hasCode } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { FileField } from '../../../../../shared/ui/FileField/FileField';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { AuthCard, AuthForm } from '../../../../auth';
import { parseCertificateFile } from '../../../domain/verifyTypes';
import { VerificationResult } from '../../components/VerificationResult/VerificationResult';
import { useIssuer, useVerifyCertificate } from '../../hooks/useVerify';
import s from './VerifyPage.module.css';

const NOT_A_CERTIFICATE =
  'This file is not a Zeld certificate. Choose the .json file you got from the employee.';

export const VerifyPage: React.FC = () => {
  const verify = useVerifyCertificate();
  const issuer = useIssuer();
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
      plain
      title="Check a certificate"
      subtitle={issuer.data && `Income certificates of ${issuer.data}`}
    >
      {issuer.data === null ? (
        <Notice tone="info">This company has not issued certificates yet.</Notice>
      ) : verify.data ? (
        <div className={s.result}>
          <VerificationResult result={verify.data} />
          <Button variant="secondary" onClick={startOver}>
            Check another file
          </Button>
        </div>
      ) : (
        <AuthForm
          submitLabel="Check certificate"
          isSubmitting={verify.isPending}
          error={requestError}
          onSubmit={(e) => void check(e)}
        >
          <FileField
            label="Certificate file"
            accept=".json,application/json"
            placeholder="Choose or drop the .json file"
            file={file}
            error={fileError ?? undefined}
            onChange={(next) => {
              setFile(next);
              setFileError(null);
            }}
          />
        </AuthForm>
      )}
    </AuthCard>
  );
};
