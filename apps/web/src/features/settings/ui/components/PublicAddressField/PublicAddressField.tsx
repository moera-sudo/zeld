// SPDX-License-Identifier: AGPL-3.0-or-later
// Address that employees open, with a check from the server side.
import React, { useState } from 'react';
import { Globe } from 'lucide-react';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { getErrorMessage, getFieldErrors } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { AddressCheck, ConnectionProblem, publicUrlSchema } from '../../../domain/settingsTypes';
import s from './PublicAddressField.module.css';

const PROBLEMS: Record<ConnectionProblem, string> = {
  unreachable:
    'The server could not open this address. Behind some routers this is normal: check it from another device.',
  certificate: 'The HTTPS certificate of this address is not valid, browsers will show a warning.',
  not_zeld: 'Something else answers at this address, not Zeld.',
};

const CheckResult: React.FC<{ check: AddressCheck }> = ({ check }) => {
  const warnings = [
    check.problem && PROBLEMS[check.problem],
    check.localOnly && 'This address works only on the server itself, employees cannot open it.',
    !check.https && 'Without HTTPS, passwords can be read inside the network.',
  ].filter(Boolean);

  return (
    <>
      {check.reachable && (
        <Notice tone="success" title="Zeld answers at this address">
          {check.publicUrl}
        </Notice>
      )}
      {warnings.length > 0 && (
        <Notice tone="warning" title="You can continue, but check this first">
          {warnings.map((warning) => (
            <span key={String(warning)} className={s.warning}>
              {warning}
            </span>
          ))}
        </Notice>
      )}
    </>
  );
};

export const PublicAddressField: React.FC<{
  value: string;
  error?: string;
  onChange: (value: string) => void;
}> = ({ value, error, onChange }) => {
  const { settingsGateway } = useContainer();
  const [isChecking, setIsChecking] = useState(false);
  const [check, setCheck] = useState<AddressCheck | null>(null);
  const [checkError, setCheckError] = useState<string | null>(null);

  const handleChange = (next: string) => {
    setCheck(null);
    setCheckError(null);
    onChange(next);
  };

  const handleCheck = async () => {
    setCheck(null);
    setCheckError(null);
    const parsed = publicUrlSchema.safeParse(value);
    if (!parsed.success) {
      setCheckError(parsed.error.issues[0].message);
      return;
    }
    setIsChecking(true);
    try {
      setCheck(await settingsGateway.checkAddress(parsed.data));
    } catch (e) {
      setCheckError(getFieldErrors(e).public_url ?? getErrorMessage(e));
    } finally {
      setIsChecking(false);
    }
  };

  return (
    <>
      <div className={s.row}>
        <TextField
          label="Public address"
          placeholder="https://zeld.company.example"
          autoComplete="off"
          value={value}
          disabled={isChecking}
          error={checkError ?? error}
          hint="Employees open it from invitation links"
          onChange={(e) => handleChange(e.target.value)}
        />
        <Button variant="secondary" loading={isChecking} onClick={handleCheck} className={s.button}>
          {!isChecking && <Globe size={18} />}
          Check
        </Button>
      </div>
      {check && <CheckResult check={check} />}
    </>
  );
};
