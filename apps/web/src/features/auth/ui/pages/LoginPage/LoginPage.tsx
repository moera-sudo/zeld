// SPDX-License-Identifier: AGPL-3.0-or-later
// Sign-in page, common for the accountant and employees.
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, Loader2 } from 'lucide-react';
import { Navigate } from 'react-router-dom';
import { getErrorMessage, getFieldErrors } from '../../../../../shared/domain/errors';
import { getHomePathByRole } from '../../../domain/authRules';
import { AuthField } from '../../components/AuthField/AuthField';
import { AuthVisual } from '../../components/AuthVisual/AuthVisual';
import { useLogin } from '../../hooks/useAuth';
import { useAuthStore } from '../../store/authStore';
import s from './LoginPage.module.css';

const loginSchema = z.object({
  login: z.string().trim().min(1, 'Enter your login').max(254, 'At most 254 characters'),
  password: z.string().min(1, 'Enter your password').max(128, 'At most 128 characters'),
});

type LoginForm = z.infer<typeof loginSchema>;

// The notice comes from outside, because auth does not know about the setup wizard
export const LoginPage: React.FC<{ notice?: React.ReactNode }> = ({ notice }) => {
  const [showPass, setShowPass] = useState(false);
  const user = useAuthStore((state) => state.user);
  const loginMutation = useLogin();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { login: '', password: '' },
  });

  if (user) return <Navigate to={getHomePathByRole(user.role)} replace />;

  const serverErrors = getFieldErrors(loginMutation.error);

  return (
    <div className={s.card}>
      <AuthVisual headline="Private payroll in Zcash — simple and secure." />

      <div className={s.formSide}>
        <div className={s.formInner}>
          <h1 className={s.title}>Sign in to Zeld</h1>
          <hr className={s.divider} />
          {notice}

          <form
            onSubmit={handleSubmit((form) => loginMutation.mutate(form))}
            className={s.form}
            noValidate
          >
            <AuthField
              label="Login"
              placeholder="accountant@example.com"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              error={errors.login?.message ?? serverErrors.login}
              {...register('login')}
            />

            <AuthField
              label="Password"
              type={showPass ? 'text' : 'password'}
              placeholder="••••••••••••"
              autoComplete="current-password"
              error={errors.password?.message ?? serverErrors.password}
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

            {loginMutation.error && (
              <p className={s.serverError} role="alert">
                {getErrorMessage(loginMutation.error)}
              </p>
            )}
          </form>
        </div>
      </div>
    </div>
  );
};
