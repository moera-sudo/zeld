// import React, { useState } from 'react';
// import { useForm } from 'react-hook-form';
// import { zodResolver } from '@hookform/resolvers/zod';
// import { z } from 'zod';
// import { Eye, EyeOff, Lock, ShieldCheck } from 'lucide-react';
// import { Link } from 'react-router-dom';
// import { Banner, Button, Card, Input } from '../../../../shared/ui/primitives';
// import { env } from '../../../../shared/config/env';
// import { DomainError } from '../../../../shared/domain/types';
// import { useLogin, useSystemBootStatus } from '../hooks/useAuth';

// const loginSchema = z.object({
//   login: z.string().trim().min(1, 'Укажите логин'),
//   password: z.string().min(1, 'Введите пароль'),
// });

// type LoginForm = z.infer<typeof loginSchema>;

// export const LoginPage: React.FC = () => {
//   const [showPass, setShowPass] = useState(false);
//   const { data: bootStatus } = useSystemBootStatus();
//   const loginMutation = useLogin();

//   const {
//     register,
//     handleSubmit,
//     setValue,
//     formState: { errors },
//   } = useForm<LoginForm>({
//     resolver: zodResolver(loginSchema),
//   });

//   const onSubmit = (data: LoginForm) => {
//     loginMutation.mutate(data);
//   };

//   const errorMessage =
//     loginMutation.error instanceof DomainError
//       ? loginMutation.error.message
//       : loginMutation.error
//         ? 'Не удалось выполнить вход. Проверьте подключение.'
//         : null;

//   const fillDemo = (login: string, password: string) => {
//     setValue('login', login);
//     setValue('password', password);
//   };

//   return (
//     <div className="mx-auto w-full max-w-md space-y-6">
//       <div className="text-center space-y-2">
//         <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
//           <ShieldCheck className="h-6 w-6" />
//         </div>
//         <h1 className="text-2xl font-semibold tracking-tight text-white">Вход в Zeld</h1>
//         <p className="text-sm text-gray-400">
//           Единый вход для администратора, бухгалтера и сотрудника
//         </p>
//       </div>

//       {bootStatus && !bootStatus.initialized && (
//         <Banner tone="warning" title="Сервер ещё не настроен">
//           Не найден ни один пользователь.{' '}
//           <Link to="/setup" className="font-semibold underline hover:text-white">
//             Перейти к мастеру первого запуска (/setup)
//           </Link>
//         </Banner>
//       )}

//       <Card>
//         <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
//           {errorMessage && (
//             <Banner tone="error" title="Ошибка входа">
//               {errorMessage}
//             </Banner>
//           )}

//           <Input
//             label="Логин"
//             placeholder="admin"
//             autoComplete="username"
//             error={errors.login?.message}
//             {...register('login')}
//           />

//           <Input
//             label="Пароль"
//             type={showPass ? 'text' : 'password'}
//             placeholder="••••••••••••"
//             autoComplete="current-password"
//             error={errors.password?.message}
//             rightSlot={
//               <button
//                 type="button"
//                 onClick={() => setShowPass((v) => !v)}
//                 className="text-gray-400 hover:text-gray-200"
//                 tabIndex={-1}
//               >
//                 {showPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
//               </button>
//             }
//             {...register('password')}
//           />

//           <Button type="submit" className="w-full" loading={loginMutation.isPending}>
//             <Lock className="h-4 w-4" />
//             Войти
//           </Button>
//         </form>
//       </Card>

//       {env.useMock && (
//         <div className="rounded-xl border border-[#1f2d45] bg-[#0e1522] p-3.5 text-xs text-gray-400">
//           <div className="mb-2 font-medium text-gray-300">Демо-роли (Mock режим):</div>
//           <div className="flex flex-wrap gap-2">
//             <button
//               type="button"
//               onClick={() => fillDemo('admin', 'AdminPassword123!')}
//               className="rounded-lg border border-[#273854] bg-[#182235] px-2.5 py-1 hover:text-white"
//             >
//               Админ
//             </button>
//             <button
//               type="button"
//               onClick={() => fillDemo('accountant', 'Accountant123!')}
//               className="rounded-lg border border-[#273854] bg-[#182235] px-2.5 py-1 hover:text-white"
//             >
//               Бухгалтер
//             </button>
//             <button
//               type="button"
//               onClick={() => fillDemo('employee', 'Employee123!')}
//               className="rounded-lg border border-[#273854] bg-[#182235] px-2.5 py-1 hover:text-white"
//             >
//               Сотрудник
//             </button>
//           </div>
//         </div>
//       )}
//     </div>
//   );
// };