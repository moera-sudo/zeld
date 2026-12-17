// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { env } from '../../../../../shared/config/env';
import { DomainError } from '../../../../../shared/domain/types';
import { useLogin, useSystemBootStatus } from '../../hooks/useAuth';
import { AuthField } from '../../components/AuthField/AuthField';
import { AuthVisual } from '../../components/AuthVisual/AuthVisual';
import s from './LoginPage.module.css';

const loginSchema = z.object({
  login: z.string().trim().min(1, 'Enter your login'),
  password: z.string().min(1, 'Enter your password'),
});

type LoginForm = z.infer<typeof loginSchema>;

const DEMO_ROLES = [
  { label: 'Admin', login: 'admin', password: 'AdminPassword123!' },
  { label: 'Accountant', login: 'accountant', password: 'Accountant123!' },
  { label: 'Employee', login: 'employee', password: 'Employee123!' },
];

export const LoginPage: React.FC = () => {
  const [showPass, setShowPass] = useState(false);
  const { data: bootStatus } = useSystemBootStatus();
  const loginMutation = useLogin();

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = (data: LoginForm) => {
    loginMutation.mutate(data);
  };

  const errorMessage =
    loginMutation.error instanceof DomainError
      ? loginMutation.error.message
      : loginMutation.error
        ? 'Sign-in failed. Check your connection.'
        : null;

  const fillDemo = (login: string, password: string) => {
    setValue('login', login, { shouldValidate: true });
    setValue('password', password, { shouldValidate: true });
  };

  const notInitialized = bootStatus && !bootStatus.initialized;

  return (
    <div className={s.card}>
      <AuthVisual headline="Private payroll in Zcash — simple and secure." />

      <div className={s.formSide}>
        <div className={s.formInner}>
          <h1 className={s.title}>Sign in to Zeld</h1>
          <hr className={s.divider} />
          {notInitialized && (
            <div className={s.notice}>
              <b>The server is not set up yet.</b> No users found.{' '}
              <Link to="/setup" className={s.link}>
                Open the setup wizard
              </Link>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className={s.form} noValidate>
            <AuthField
              label="Login"
              placeholder="admin"
              autoComplete="username"
              error={errors.login?.message}
              {...register('login')}
            />

            <AuthField
              label="Password"
              type={showPass ? 'text' : 'password'}
              placeholder="••••••••••••"
              autoComplete="current-password"
              error={errors.password?.message}
              rightSlot={
                <button
                  type="button"
                  className={s.eye}
                  onClick={() => setShowPass((v) => !v)}
                  aria-label={showPass ? 'Hide password' : 'Show password'}
                >
                  {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              }
              {...register('password')}
            />

            <button type="submit" className={s.submit} disabled={loginMutation.isPending}>
              {loginMutation.isPending && <Loader2 size={18} className={s.spin} />}
              Sign in
            </button>

            {errorMessage && (
              <p className={s.serverError} role="alert">
                {errorMessage}
              </p>
            )}
          </form>


          {env.useMock && (
            <div className={s.demo}>
              <span className={s.demoTitle}>Demo roles</span>
              <div className={s.demoChips}>
                {DEMO_ROLES.map((r) => (
                  <button
                    key={r.login}
                    type="button"
                    className={s.chip}
                    onClick={() => fillDemo(r.login, r.password)}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
