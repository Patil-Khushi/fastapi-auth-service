import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from './AuthContext';

interface RequireGuestProps {
  children: React.ReactElement;
}

/**
 * RequireGuest — redirects authenticated users away from guest-only routes.
 *
 * - While auth state is loading, renders nothing (avoids flash redirect).
 * - When authenticated, redirects to /profile (FR-11).
 * - When unauthenticated, renders the guest child.
 */
const RequireGuest: React.FC<RequireGuestProps> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return null;
  }

  if (isAuthenticated) {
    return <Navigate to="/profile" replace />;
  }

  return children;
};

export default RequireGuest;
