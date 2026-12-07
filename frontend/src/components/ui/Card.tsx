import React from 'react';
import { cn } from '../../lib/utils';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
}

export const Card: React.FC<CardProps> = ({ children, className, ...props }) => {
  return (
    <div
      className={cn(
        'bg-white border border-[#E2E8F0] rounded-[12px] p-6 shadow-xs',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
};

