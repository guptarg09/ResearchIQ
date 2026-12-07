import React, { forwardRef } from 'react';
import { cn } from '../../lib/utils';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  leftIcon?: React.ReactNode;
  rightElement?: React.ReactNode;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, helperText, leftIcon, rightElement, className, id, ...props }, ref) => {
    const inputId = id || props.name;

    return (
      <div className="w-full flex flex-col gap-1.5 text-left">
        {label && (
          <label htmlFor={inputId} className="text-xs font-semibold text-[#0F172A]">
            {label}
          </label>
        )}
        <div className="relative flex items-center">
          {leftIcon && (
            <div className="absolute left-3 text-[#64748B] pointer-events-none flex items-center justify-center">
              {leftIcon}
            </div>
          )}
          <input
            id={inputId}
            ref={ref}
            className={cn(
              'w-full h-10 px-3.5 text-sm bg-white border rounded-[10px] text-[#0F172A] placeholder-[#94A3B8]',
              'transition-all duration-150 outline-none focus:ring-2 focus:ring-[#4F46E5]/20 focus:border-[#4F46E5]',
              error ? 'border-[#DC2626] focus:border-[#DC2626] focus:ring-[#DC2626]/20' : 'border-[#E2E8F0]',
              leftIcon && 'pl-10',
              rightElement && 'pr-10',
              'disabled:bg-[#F8FAFC] disabled:cursor-not-allowed disabled:text-[#94A3B8]',
              className
            )}
            {...props}
          />
          {rightElement && (
            <div className="absolute right-3 flex items-center justify-center">
              {rightElement}
            </div>
          )}
        </div>
        {error && <span className="text-xs font-medium text-[#DC2626]">{error}</span>}
        {!error && helperText && (
          <span className="text-xs text-[#64748B]">{helperText}</span>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';

