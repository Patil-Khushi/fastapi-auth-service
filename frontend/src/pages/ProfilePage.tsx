import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

const ProfilePage: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);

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

  return (
    <div className="auth-page">
      <div className="auth-card">
        <h1 className="auth-card__title">Profile</h1>
        {user && (
          <div>
            <p className="profile__field">
              <strong>Name:</strong> {user.fullName}
            </p>
            <p className="profile__field profile__field--spaced">
              <strong>Email:</strong> {user.email}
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
