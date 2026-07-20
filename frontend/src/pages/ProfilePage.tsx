import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import * as authApi from '../api/auth';
import { ApiClientError } from '../api/client';
import type { User } from '../api/types';

const ProfilePage: React.FC = () => {
  const { user: contextUser, logout } = useAuth();
  const navigate = useNavigate();
  const [user, setUser] = useState<User | null>(contextUser);
  const [isFetching, setIsFetching] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);

  // Protected pages load profile via GET /auth/me
  useEffect(() => {
    let cancelled = false;
    setIsFetching(true);
    setFetchError(null);
    authApi
      .me()
      .then((fetchedUser) => {
        if (!cancelled) {
          setUser(fetchedUser);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          if (err instanceof ApiClientError) {
            setFetchError(err.message);
          } else {
            setFetchError('Something went wrong. Please try again.');
          }
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsFetching(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleLogout = async () => {
    setIsLoggingOut(true);
    setLogoutError(null);
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch {
      setIsLoggingOut(false);
      setLogoutError('Something went wrong. Please try again.');
    }
  };

  const displayUser = user ?? contextUser;

  return (
    <div className="auth-page">
      <div className="auth-card">
        <h1 className="auth-card__title">Profile</h1>

        {isFetching && (
          <p className="auth-card__subtitle" aria-live="polite" aria-busy="true">
            Loading…
          </p>
        )}

        {fetchError && !isFetching && (
          <div
            className="alert-banner alert-banner--error"
            role="alert"
            aria-live="polite"
          >
            {fetchError}
          </div>
        )}

        {displayUser && !isFetching && (
          <div>
            <p className="profile__field">
              <strong>Name:</strong> {displayUser.fullName}
            </p>
            <p className="profile__field profile__field--spaced">
              <strong>Email:</strong> {displayUser.email}
            </p>
          </div>
        )}

        {logoutError && (
          <div
            className="alert-banner alert-banner--error"
            role="alert"
            aria-live="polite"
          >
            {logoutError}
          </div>
        )}

        <button
          type="button"
          className="auth-submit-btn"
          onClick={handleLogout}
          disabled={isLoggingOut}
          aria-busy={isLoggingOut}
        >
          {isLoggingOut ? (
            <>
              <span className="spinner" aria-hidden="true" />
              Logging out…
            </>
          ) : (
            'Log out'
          )}
        </button>
      </div>
    </div>
  );
};

export default ProfilePage;
