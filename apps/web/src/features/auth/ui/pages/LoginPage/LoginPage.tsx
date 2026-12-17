import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { env } from '../../../../../shared/config/env';
import { DomainError } from '../../../../../shared/domain/types';
import { useLogin, useSystemBootStatus } from '../../hooks/useAuth';
import s from './LoginPage.module.css';

const loginSchema = z.object({
  login: z.string().trim().min(1, 'Укажите логин'),
  password: z.string().min(1, 'Введите пароль'),
});

type LoginForm = z.infer<typeof loginSchema>;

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
        ? 'Не удалось выполнить вход. Проверьте подключение.'
        : null;

  const fillDemo = (login: string, password: string) => {
    setValue('login', login);
    setValue('password', password);
  };

  return (
    <div className={s.page}>
      <div className={s.window}>
        <div className={s.visual}>
          <div className={s.visualText}>
            <span className={s.brand}>ZELD</span>
            <span className={s.tagline}>Private Payroll</span>
          </div>
        </div>

        <div className={s.formSide}>
          <h1 className={s.title}>Вход в Zeld</h1>
          <p className={s.subtitle}>Единый вход для администратора, бухгалтера и сотрудника</p>

          {bootStatus && !bootStatus.initialized && (
            <div className={`${s.notice} ${s.noticeWarning}`}>
              <b>Сервер ещё не настроен.</b> Не найден ни один пользователь.{' '}
              <Link to="/setup" className={s.link}>
                Перейти к мастеру первого запуска
              </Link>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className={s.form}>
            <label className={s.field}>
              <span className={s.label}>Логин</span>
              <input
                className={s.input}
                placeholder="admin"
                autoComplete="username"
                {...register('login')}
              />
              {errors.login && <span className={s.error}>{errors.login.message}</span>}
            </label>

            <label className={s.field}>
              <span className={s.label}>Пароль</span>
              <div className={s.inputWrap}>
                <input
                  className={s.input}
                  type={showPass ? 'text' : 'password'}
                  placeholder="••••••••••••"
                  autoComplete="current-password"
                  {...register('password')}
                />
                <button
                  type="button"
                  className={s.eye}
                  onClick={() => setShowPass((v) => !v)}
                  tabIndex={-1}
                >
                  {showPass ? <Eye size={16} /> : <EyeOff size={16} />}
                </button>
              </div>
              {errors.password && <span className={s.error}>{errors.password.message}</span>}
              {errorMessage && <span className={s.error}>{errorMessage}</span>}
            </label>

            <button type="submit" className={s.submit} disabled={loginMutation.isPending}>
              {loginMutation.isPending && <Loader2 size={16} className={s.spin} />}
              Войти
            </button>
          </form>
        </div>
      </div>

      {env.useMock && (
        <div className={s.demo}>
          <div className={s.demoTitle}>Демо-роли (Mock режим):</div>
          <div className={s.demoButtons}>
            <button
              type="button"
              className={s.demoButton}
              onClick={() => fillDemo('admin', 'AdminPassword123!')}
            >
              Админ
            </button>
            <button
              type="button"
              className={s.demoButton}
              onClick={() => fillDemo('accountant', 'Accountant123!')}
            >
              Бухгалтер
            </button>
            <button
              type="button"
              className={s.demoButton}
              onClick={() => fillDemo('employee', 'Employee123!')}
            >
              Сотрудник
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
