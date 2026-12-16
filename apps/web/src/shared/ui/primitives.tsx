import React from 'react';
import { AlertCircle, CheckCircle2, Info, Loader2 } from 'lucide-react';

export const Card: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({
  className = '',
  children,
  ...props
}) => (
  <div
    className={`rounded-2xl border border-[#1f2d45] bg-[#111927] p-6 shadow-xl ${className}`}
    {...props}
  >
    {children}
  </div>
);

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  loading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  loading = false,
  disabled,
  className = '',
  children,
  ...props
}) => {
  const base =
    'inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition focus:outline-none focus:ring-2 focus:ring-emerald-500/50 disabled:cursor-not-allowed disabled:opacity-50';

  const variants = {
    primary: 'bg-emerald-500 text-slate-950 hover:bg-emerald-400',
    secondary: 'border border-[#273854] bg-[#182235] text-gray-100 hover:bg-[#1f2c44]',
    ghost: 'text-gray-300 hover:bg-[#182235] hover:text-white',
    danger: 'bg-rose-500/15 text-rose-300 border border-rose-500/30 hover:bg-rose-500/25',
  };

  return (
    <button
      disabled={disabled || loading}
      className={`${base} ${variants[variant]} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
};

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
  rightSlot?: React.ReactNode;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, hint, rightSlot, className = '', ...props }, ref) => (
    <div className="space-y-1.5">
      {label && <label className="block text-sm font-medium text-gray-200">{label}</label>}
      <div className="relative">
        <input
          ref={ref}
          className={`w-full rounded-xl border bg-[#0b111c] px-3.5 py-2.5 text-sm text-white placeholder-gray-500 transition focus:outline-none focus:ring-2 ${
            error
              ? 'border-rose-500/70 focus:ring-rose-500/30'
              : 'border-[#25354f] focus:border-emerald-500/70 focus:ring-emerald-500/25'
          } ${rightSlot ? 'pr-10' : ''} ${className}`}
          {...props}
        />
        {rightSlot && (
          <div className="absolute inset-y-0 right-3 flex items-center">{rightSlot}</div>
        )}
      </div>
      {error && <p className="text-xs text-rose-400">{error}</p>}
      {!error && hint && <p className="text-xs text-gray-400">{hint}</p>}
    </div>
  ),
);
Input.displayName = 'Input';

export const Badge: React.FC<{
  tone?: 'emerald' | 'amber' | 'blue' | 'rose' | 'neutral';
  children: React.ReactNode;
}> = ({ tone = 'neutral', children }) => {
  const tones = {
    emerald: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    blue: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
    rose: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    neutral: 'bg-slate-700/40 text-gray-300 border-slate-600/40',
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${tones[tone]}`}
    >
      {children}
    </span>
  );
};

export const Banner: React.FC<{
  tone?: 'info' | 'success' | 'warning' | 'error';
  title?: string;
  children: React.ReactNode;
}> = ({ tone = 'info', title, children }) => {
  const styles = {
    info: 'border-blue-500/30 bg-blue-500/10 text-blue-200',
    success: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200',
    warning: 'border-amber-500/30 bg-amber-500/10 text-amber-200',
    error: 'border-rose-500/30 bg-rose-500/10 text-rose-200',
  };
  const icons = {
    info: <Info className="h-4 w-4 shrink-0 text-blue-400" />,
    success: <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />,
    warning: <AlertCircle className="h-4 w-4 shrink-0 text-amber-400" />,
    error: <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />,
  };

  return (
    <div className={`flex items-start gap-3 rounded-xl border p-3.5 text-sm ${styles[tone]}`}>
      <div className="mt-0.5">{icons[tone]}</div>
      <div className="space-y-0.5">
        {title && <div className="font-semibold">{title}</div>}
        <div className="text-xs leading-relaxed opacity-90">{children}</div>
      </div>
    </div>
  );
};