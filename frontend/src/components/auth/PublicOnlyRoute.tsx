import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/useAuth';
import { Loader2 } from 'lucide-react';

export const PublicOnlyRoute: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen w-full flex flex-col items-center justify-center bg-[#F8FAFC]">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="w-8 h-8 text-[#4F46E5] animate-spin" />
          <span className="text-sm font-medium text-[#64748B]">Loading...</span>
        </div>
      </div>
    );
  }

  if (isAuthenticated) {
    const fromLocation =
      location.state?.from?.pathname && location.state.from.pathname !== '/login'
        ? `${location.state.from.pathname}${location.state.from.search || ''}`
        : '/';

    return <Navigate to={fromLocation} replace />;
  }

  return children ? <>{children}</> : <Outlet />;
};

