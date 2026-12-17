// SPDX-License-Identifier: AGPL-3.0-or-later
// Sign-in page, common for the accountant and employees.
import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Navigate } from 'react-router-dom';
import { getErrorMessage, getFieldErrors } from '../../../../../shared/domain/errors';
import { getHomePathByRole } from '../../../domain/authRules';
import { AuthCard } from '../../components/AuthCard/AuthCard';
import { AuthField } from '../../components/AuthField/AuthField';
import { AuthForm } from '../../components/AuthForm/AuthForm';
import { AuthPasswordField } from '../../components/AuthPasswordField/AuthPasswordField';
import { useLogin } from '../../hooks/useAuth';
import { useAuthStore } from '../../store/authStore';

const loginSchema = z.object({
  login: z.string().trim().min(1, 'Enter your login').max(254, 'At most 254 characters'),
  password: z.string().min(1, 'Enter your password').max(128, 'At most 128 characters'),
});

type LoginForm = z.infer<typeof loginSchema>;

// The notice comes from outside, because auth does not know about the setup wizard
export const LoginPage: React.FC<{ notice?: React.ReactNode }> = ({ notice }) => {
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
    <AuthCard title="Sign in to Zeld">
      {notice}
      <AuthForm
        submitLabel="Sign in"
        isSubmitting={loginMutation.isPending}
        error={loginMutation.error ? getErrorMessage(loginMutation.error) : null}
        onSubmit={handleSubmit((form) => loginMutation.mutate(form))}
      >
        <AuthField
          label="Login"
          placeholder="Your login"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          error={errors.login?.message ?? serverErrors.login}
          {...register('login')}
        />
        <AuthPasswordField
          label="Password"
          placeholder="••••••••••••"
          autoComplete="current-password"
          error={errors.password?.message ?? serverErrors.password}
          {...register('password')}
        />
      </AuthForm>
    </AuthCard>
  );
};
