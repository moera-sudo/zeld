// SPDX-License-Identifier: AGPL-3.0-or-later
// Page of a one-time invitation link: an employee sets a login and a password, or a new password.
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Navigate, useLocation } from 'react-router-dom';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { getErrorMessage, getFieldError, hasCode } from '../../../../../shared/domain/errors';
import { Button } from '../../../../../shared/ui/Button/Button';
import { MessageCard } from '../../../../../shared/ui/MessageCard/MessageCard';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import { PasswordPair } from '../../../../../shared/ui/PasswordPair/PasswordPair';
import { TextField } from '../../../../../shared/ui/TextField/TextField';
import { getHomePathByRole, useAuthStore } from '../../../../auth';
import {
  passwordResetSchema,
  readInviteToken,
  registrationSchema,
  StartedInvite,
} from '../../../domain/inviteTypes';
import s from './InvitePage.module.css';

// Invitations are only for employees
const EMPLOYEE_HOME = getHomePathByRole('employee');

// Not useMutation: it would keep the password in its cache
const useInviteAction = () => {
  const { session } = useContainer();
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [isDone, setIsDone] = useState(false);

  const signInWith = async (getToken: () => Promise<string>) => {
    setIsRunning(true);
    setError(null);
    try {
      await session.open(await getToken());
      setIsDone(true);
    } catch (e) {
      setError(e);
      setIsRunning(false);
    }
  };
  return { isRunning, error, isDone, signInWith };
};

const ExpiredLink: React.FC = () => (
  <MessageCard title="The link does not work">
    <Notice tone="warning">
      The invitation link is used or has expired. Ask the accountant for a new one, it is valid for
      5 minutes.
    </Notice>
  </MessageCard>
);

const RegisterForm: React.FC<{ invite: StartedInvite }> = ({ invite }) => {
  const { invitesGateway } = useContainer();
  const action = useInviteAction();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof registrationSchema>>({
    resolver: zodResolver(registrationSchema),
    defaultValues: { login: '', password: '', confirmPassword: '' },
  });

  if (action.isDone) return <Navigate to={EMPLOYEE_HOME} replace />;
  if (hasCode(action.error, 'invalid_invite')) return <ExpiredLink />;
  const submit = handleSubmit(({ login, password }) =>
    action.signInWith(() =>
      invitesGateway.register({ registrationToken: invite.registrationToken, login, password }),
    ),
  );

  return (
    <MessageCard title={`Join ${invite.companyName}`}>
      <form className={s.form} onSubmit={submit} noValidate>
        <p className={s.text}>Choose the login and the password you will sign in with.</p>
        <TextField
          label="Login"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          autoFocus
          error={errors.login?.message ?? getFieldError(action.error, 'login', 'login_taken')}
          {...register('login')}
        />
        <PasswordPair
          label="Password"
          rule="At least 10 characters"
          password={{
            error: errors.password?.message ?? getFieldError(action.error, 'password'),
            ...register('password'),
          }}
          confirm={{ error: errors.confirmPassword?.message, ...register('confirmPassword') }}
        />
        {Boolean(action.error) && !hasCode(action.error, 'login_taken', 'validation_error') && (
          <Notice tone="error">{getErrorMessage(action.error)}</Notice>
        )}
        <Button type="submit" loading={action.isRunning}>
          Create account
        </Button>
      </form>
    </MessageCard>
  );
};

const ResetForm: React.FC<{ invite: StartedInvite }> = ({ invite }) => {
  const { invitesGateway } = useContainer();
  const action = useInviteAction();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof passwordResetSchema>>({
    resolver: zodResolver(passwordResetSchema),
    defaultValues: { password: '', confirmPassword: '' },
  });

  if (action.isDone) return <Navigate to={EMPLOYEE_HOME} replace />;
  if (hasCode(action.error, 'invalid_invite')) return <ExpiredLink />;
  const submit = handleSubmit(({ password }) =>
    action.signInWith(() => invitesGateway.resetPassword(invite.registrationToken, password)),
  );

  return (
    <MessageCard title="New password">
      <form className={s.form} onSubmit={submit} noValidate>
        <p className={s.text}>
          {invite.companyName}, login <b>{invite.login}</b>. Other sessions will be signed out.
        </p>
        <PasswordPair
          label="New password"
          rule="At least 10 characters"
          password={{
            autoFocus: true,
            error: errors.password?.message ?? getFieldError(action.error, 'password'),
            ...register('password'),
          }}
          confirm={{ error: errors.confirmPassword?.message, ...register('confirmPassword') }}
        />
        {Boolean(action.error) && !hasCode(action.error, 'validation_error') && (
          <Notice tone="error">{getErrorMessage(action.error)}</Notice>
        )}
        <Button type="submit" loading={action.isRunning}>
          Save password
        </Button>
      </form>
    </MessageCard>
  );
};

export const InvitePage: React.FC = () => {
  const { invitesGateway } = useContainer();
  const { hash } = useLocation();
  const user = useAuthStore((state) => state.user);
  const [token] = useState(() => readInviteToken(hash));
  const [invite, setInvite] = useState<StartedInvite | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<unknown>(null);

  if (!token || hasCode(error, 'invalid_invite')) return <ExpiredLink />;
  if (invite) {
    return invite.purpose === 'registration' ? (
      <RegisterForm invite={invite} />
    ) : (
      <ResetForm invite={invite} />
    );
  }

  const start = async () => {
    setIsStarting(true);
    setError(null);
    try {
      setInvite(await invitesGateway.start(token));
      // The link is used up now, it must not stay in the address bar or the history
      window.history.replaceState(null, '', window.location.pathname);
    } catch (e) {
      setError(e);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <MessageCard title="You are invited to Zeld">
      <p className={s.text}>
        The link works once. After you press Start you have 30 minutes to finish.
      </p>
      {user && (
        <Notice tone="warning">
          You are signed in as {user.login}. Finishing the invitation signs you in as the new user.
        </Notice>
      )}
      {Boolean(error) && <Notice tone="error">{getErrorMessage(error)}</Notice>}
      <Button loading={isStarting} onClick={() => void start()}>
        Start
      </Button>
    </MessageCard>
  );
};
