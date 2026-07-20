import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './AuthContext';

interface RequireAuthProps {
  children: React.ReactElement;
}

/**
 * RequireAuth — guards protected routes.
 *
 * - While auth state is loading (silent refresh on mount), renders nothing
 *   so we don't flash the login redirect.
 * - When unauthenticated, redirects to /login?next=<original-path> (FR-10).
 * - When authenticated, renders the protected child.
 */
const RequireAuth: React.FC<RequireAuthProps> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  // Suppress redirect until the initial silent-refresh attempt completes.
  if (isLoading) {
    return null;
  }

  if (!isAuthenticated) {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }

  return children;
};

export default RequireAuth;
