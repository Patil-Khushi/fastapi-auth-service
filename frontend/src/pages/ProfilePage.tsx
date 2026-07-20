import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

const ProfilePage: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: '32rem' }}>
        <h1 className="auth-card__title">Profile</h1>
        {user && (
          <div>
            <p style={{ marginBottom: '0.5rem' }}>
              <strong>Name:</strong> {user.fullName}
            </p>
            <p style={{ marginBottom: '1.5rem' }}>
              <strong>Email:</strong> {user.email}
            </p>
          </div>
        )}
        <button className="auth-submit-btn" onClick={handleLogout}>
          Log out
        </button>
      </div>
    </div>
  );
};

export default ProfilePage;
