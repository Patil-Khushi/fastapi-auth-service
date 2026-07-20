import React from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { validateResetPasswordFields } from '../validation';
import { useAuthForm } from '../hooks/useAuthForm';
import * as authApi from '../../../api/auth';
import { ApiClientError } from '../../../api/client';
import Branding from '../components/Branding';
import AuthCard from '../components/AuthCard';
import PasswordField from '../components/PasswordField';
import PasswordStrengthMeter from '../components/PasswordStrengthMeter';
import SubmitButton from '../components/SubmitButton';
import AlertBanner from '../components/AlertBanner';

interface ResetFormValues extends Record<string, unknown> {
  password: string;
  confirmPassword: string;
}

const ResetPasswordPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') ?? '';

  const {
    values,
    errors,
    status,
    formError,
    isSubmitting,
    handleChange,
    handleBlur,
    handleSubmit,
  } = useAuthForm<ResetFormValues>({
    initialValues: { password: '', confirmPassword: '' },
    validate: validateResetPasswordFields,
    onSubmit: async (vals) => {
      try {
        await authApi.resetPassword({
          token,
          password: vals.password,
          confirmPassword: vals.confirmPassword,
        });
      } catch (err: unknown) {
        if (err instanceof ApiClientError && err.code === 'INVALID_TOKEN') {
          throw new Error('This reset link is invalid or has expired.');
        }
        throw err;
      }
    },
  });

  // No token at all — show invalid state immediately
  if (!token) {
    return (
      <div className="auth-page">
        <Branding />
        <AuthCard title="Link expired">
          <AlertBanner
            variant="error"
            message="This reset link is invalid or has expired."
          />
          <Link className="auth-submit-btn" to="/forgot-password">
            Request a new link
          </Link>
        </AuthCard>
      </div>
    );
  }

  if (status === 'success') {
    return (
      <div className="auth-page">
        <Branding />
        <AuthCard title="All set">
          <AlertBanner
            variant="success"
            message="Your password has been updated. You can now sign in."
          />
          <Link className="auth-btn-secondary" to="/login">
            Back to sign in
          </Link>
        </AuthCard>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <Branding />
      <AuthCard title="Choose a new password" subtitle="Enter and confirm your new password.">
        <form onSubmit={handleSubmit} noValidate>
          {formError && <AlertBanner variant="error" message={formError} />}

          <PasswordField
            id="reset-password"
            label="New password"
            value={values.password}
            hasError={Boolean(errors.password)}
            errorMessage={errors.password}
            autoComplete="new-password"
            noMargin
            onChange={(val) => handleChange('password', val)}
            onBlur={() => handleBlur('password')}
          />

          <PasswordStrengthMeter password={values.password} />

          <PasswordField
            id="reset-confirmPassword"
            label="Confirm new password"
            value={values.confirmPassword}
            placeholder="Re-enter new password"
            hasError={Boolean(errors.confirmPassword)}
            errorMessage={errors.confirmPassword}
            autoComplete="new-password"
            onChange={(val) => handleChange('confirmPassword', val)}
            onBlur={() => handleBlur('confirmPassword')}
          />

          <SubmitButton
            isSubmitting={isSubmitting}
            label="Update password"
            loadingLabel="Updating…"
          />
        </form>
      </AuthCard>
    </div>
  );
};

export default ResetPasswordPage;
