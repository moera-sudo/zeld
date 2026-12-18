// SPDX-License-Identifier: AGPL-3.0-or-later
// Page of a one-time invitation link: an employee sets a login and a password, or a new password.
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Navigate, useLocation } from 'react-router-dom';
import { useContainer } from '../../../../../app/di/ContainerContext';
import { getErrorMessage, getFieldError, hasCode } from '../../../../../shared/domain/errors';
import { Notice } from '../../../../../shared/ui/Notice/Notice';
import {
  AuthCard,
  AuthField,
  AuthForm,
  AuthPasswordField,
  getHomePathByRole,
  useAuthStore,
} from '../../../../auth';
import {
  passwordResetSchema,
  readInviteToken,
  registrationSchema,
  StartedInvite,
} from '../../../domain/inviteTypes';

// Invitations are only for employees
const EMPLOYEE_HOME = getHomePathByRole('employee');
const PASSWORD_RULE = 'At least 10 characters';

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

// Field errors are shown under the fields, everything else under the button
const getFormError = (error: unknown, ...fieldCodes: string[]) =>
  error && !hasCode(error, 'validation_error', ...fieldCodes) ? getErrorMessage(error) : null;

const ExpiredLink: React.FC = () => (
  <AuthCard
    title="The link does not work"
    subtitle="It is used or has expired. Ask the accountant for a new one."
  />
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

  return (
    <AuthCard title={`Join ${invite.companyName}`}>
      <AuthForm
        submitLabel="Create account"
        isSubmitting={action.isRunning}
        error={getFormError(action.error, 'login_taken')}
        onSubmit={handleSubmit(({ login, password }) =>
          action.signInWith(() =>
            invitesGateway.register({
              registrationToken: invite.registrationToken,
              login,
              password,
            }),
          ),
        )}
      >
        <AuthField
          label="Login"
          placeholder="Your login"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          autoFocus
          error={errors.login?.message ?? getFieldError(action.error, 'login', 'login_taken')}
          {...register('login')}
        />
        <AuthPasswordField
          label="Password"
          placeholder={PASSWORD_RULE}
          autoComplete="new-password"
          error={errors.password?.message ?? getFieldError(action.error, 'password')}
          {...register('password')}
        />
        <AuthPasswordField
          label="Repeat password"
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          {...register('confirmPassword')}
        />
      </AuthForm>
    </AuthCard>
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

  return (
    <AuthCard
      title="New password"
      subtitle={
        <>
          {invite.companyName}, login <b>{invite.login}</b>. Other sessions will be signed out.
        </>
      }
    >
      <AuthForm
        submitLabel="Save password"
        isSubmitting={action.isRunning}
        error={getFormError(action.error)}
        onSubmit={handleSubmit(({ password }) =>
          action.signInWith(() => invitesGateway.resetPassword(invite.registrationToken, password)),
        )}
      >
        <AuthPasswordField
          label="New password"
          placeholder={PASSWORD_RULE}
          autoComplete="new-password"
          autoFocus
          error={errors.password?.message ?? getFieldError(action.error, 'password')}
          {...register('password')}
        />
        <AuthPasswordField
          label="Repeat password"
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          {...register('confirmPassword')}
        />
      </AuthForm>
    </AuthCard>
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

  const start = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsStarting(true);
    setError(null);
    try {
      setInvite(await invitesGateway.start(token));
      // The link is used up now, it must not stay in the address bar or the history
      window.history.replaceState(null, '', window.location.pathname);
    } catch (err) {
      setError(err);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <AuthCard
      title="You are invited to Zeld"
      subtitle="The link works once. After Start you have 30 minutes to finish."
    >
      <AuthForm
        submitLabel="Start"
        isSubmitting={isStarting}
        error={error ? getErrorMessage(error) : null}
        onSubmit={(e) => void start(e)}
      >
        {user && (
          <Notice tone="warning">
            You are signed in as {user.login}. Finishing the invitation signs you in as the new
            user.
          </Notice>
        )}
      </AuthForm>
    </AuthCard>
  );
};
