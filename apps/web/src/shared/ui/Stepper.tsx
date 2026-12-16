import React from 'react';
import { Check } from 'lucide-react';

interface Step {
  id: number;
  title: string;
}

export const Stepper: React.FC<{ steps: Step[]; currentStep: number }> = ({
  steps,
  currentStep,
}) => (
  <nav aria-label="Прогресс настройки" className="mb-8">
    <ol className="grid grid-cols-5 gap-2">
      {steps.map((step) => {
        const done = step.id < currentStep;
        const active = step.id === currentStep;
        return (
          <li key={step.id} className="flex flex-col gap-2">
            <div className="flex items-center gap-2">
              <div
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-xs font-semibold transition ${
                  done
                    ? 'border-emerald-500 bg-emerald-500 text-slate-950'
                    : active
                      ? 'border-emerald-400 bg-emerald-500/15 text-emerald-300'
                      : 'border-[#273854] bg-[#182235] text-gray-500'
                }`}
              >
                {done ? <Check className="h-3.5 w-3.5" /> : step.id}
              </div>
              <div
                className={`h-0.5 flex-1 rounded ${
                  done ? 'bg-emerald-500' : 'bg-[#1f2d45]'
                }`}
              />
            </div>
            <span
              className={`text-xs font-medium ${
                active ? 'text-white' : done ? 'text-emerald-300' : 'text-gray-500'
              }`}
            >
              {step.title}
            </span>
          </li>
        );
      })}
    </ol>
  </nav>
);