// SPDX-License-Identifier: AGPL-3.0-or-later
// Tells on the sign-in page that the setup is not finished.
import React from 'react';
import { Link } from 'react-router-dom';
import { useSetupStatus } from '../../hooks/useSetupStatus';
import s from './SetupNotice.module.css';

export const SetupNotice: React.FC = () => {
  const { data: setup } = useSetupStatus();
  if (!setup || setup.step === 'completed') return null;

  return (
    <div className={s.notice}>
      {setup.step === 'company' ? (
        <>
          <b>The server is not set up yet.</b> No users found.{' '}
          <Link to="/setup" className={s.link}>
            Open the setup wizard
          </Link>
        </>
      ) : (
        <>
          <b>The setup is not finished.</b> Sign in as the accountant to continue it.
        </>
      )}
    </div>
  );
};
