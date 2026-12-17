import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Eye, EyeOff } from 'lucide-react';
import { Banner, Button, Input } from '../../../../shared/ui/primitives';
import { SetupDraft } from '../../domain/setupTypes';
import { companyAccountSchema, getPasswordStrength } from '../../domain/setupValidation';
import { z } from 'zod';

type FormValues = z.infer<typeof companyAccountSchema>;

export const StepCompanyAccount: React.FC<{
  draft: SetupDraft;
  onNext: (patch: Partial<SetupDraft>) => void;
}> = ({ draft, onNext }) => {
  const [showPass, setShowPass] = useState(false);

  const {
    register,
    watch,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(companyAccountSchema),
    defaultValues: {
      companyName: draft.companyName,
      adminName: draft.adminName,
      adminLogin: draft.adminLogin,
      password: draft.password,
      confirmPassword: draft.password,
    },
  });

  const passwordValue = watch('password') ?? '';
  const strength = getPasswordStrength(passwordValue);

  const strengthColors = [
    'bg-rose-500',
    'bg-rose-400',
    'bg-amber-400',
    'bg-emerald-400',
    'bg-emerald-500',
  ];

  const submit = (values: FormValues) => {
    onNext({
      companyName: values.companyName,
      adminName: values.adminName,
      adminLogin: values.adminLogin,
      password: values.password,
    });
  };

  return (
    <form onSubmit={handleSubmit(submit)} className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-white">1. Company and administrator</h2>
        <p className="text-sm text-gray-400">
          Create the server owner's account and set a master password.
        </p>
      </div>

      <Banner tone="info" title="Why a strong password matters">
        This password encrypts the spending key on the server (Argon2id + XChaCha20-Poly1305). Without it
        you cannot approve payouts or restore access.
      </Banner>

      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Company name"
          placeholder="Acme Crypto"
          error={errors.companyName?.message}
          {...register('companyName')}
        />
        <Input
          label="Administrator name"
          placeholder="Alikhan"
          error={errors.adminName?.message}
          {...register('adminName')}
        />
      </div>

      <Input
        label="Administrator login"
        placeholder="admin"
        error={errors.adminLogin?.message}
        {...register('adminLogin')}
      />

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Input
            label="Password"
            type={showPass ? 'text' : 'password'}
            placeholder="At least 10 characters"
            error={errors.password?.message}
            rightSlot={
              <button
                type="button"
                onClick={() => setShowPass((v) => !v)}
                className="text-gray-400 hover:text-gray-200"
                tabIndex={-1}
              >
                {showPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            }
            {...register('password')}
          />
          {passwordValue.length > 0 && (
            <div className="space-y-1">
              <div className="flex gap-1">
                {[0, 1, 2, 3].map((i) => (
                  <div
                    key={i}
                    className={`h-1 flex-1 rounded-full transition ${
                      i < strength.score ? strengthColors[strength.score] : 'bg-[#1f2d45]'
                    }`}
                  />
                ))}
              </div>
              <p className="text-xs text-gray-400">Strength: {strength.label}</p>
            </div>
          )}
        </div>

        <Input
          label="Repeat password"
          type={showPass ? 'text' : 'password'}
          placeholder="••••••••••"
          error={errors.confirmPassword?.message}
          {...register('confirmPassword')}
        />
      </div>

      <div className="flex justify-end pt-2">
        <Button type="submit">Next: Network and node</Button>
      </div>
    </form>
  );
};