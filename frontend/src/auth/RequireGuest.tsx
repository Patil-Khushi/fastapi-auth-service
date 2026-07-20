import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from './AuthContext';

interface RequireGuestProps {
  children: React.ReactElement;
}

/**
 * RequireGuest — redirects authenticated users away from guest-only routes.
 *
 * The /reset-password route is guest-only but should NOT redirect to /profile
 * when accessed by an unauthenticated user (the token in the URL is the
 * authentication mechanism for this one-time action). It only redirects
 * authenticated users to /profile, consistent with FR-11.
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
