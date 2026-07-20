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
        if (err instanceof ApiClientError) {
          if (err.code === 'INVALID_TOKEN') {
            throw new Error('This reset link is invalid or has expired.');
          }
          if (
            err.code === 'VALIDATION_ERROR' &&
            err.details &&
            err.details.length > 0
          ) {
            throw new Error(err.details[0].message);
          }
          throw new Error(err.message);
        }
        throw err;
      }
    },
  });

  // No token in the URL — show invalid state immediately without making an API call
  if (!token) {
    return (
      <div className="auth-page">
        <Branding />
        <AuthCard
          title="Link expired"
          footer={
            <Link className="auth-link" to="/forgot-password">
              Request a new link
            </Link>
          }
        >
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

  // Success state — password updated
  if (status === 'success') {
    return (
      <div className="auth-page">
        <Branding />
        <AuthCard
          title="All set"
          footer={
            <Link className="auth-link" to="/login">
              Back to sign in
            </Link>
          }
        >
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

  // Default — show the reset form
  return (
    <div className="auth-page">
      <Branding />
      <AuthCard
        title="Choose a new password"
        subtitle="Enter and confirm your new password."
        footer={
          <Link className="auth-link" to="/login">
            Back to sign in
          </Link>
        }
      >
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
            disabled={isSubmitting}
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
            disabled={isSubmitting}
            onChange={(val) => handleChange('confirmPassword', val)}
            onBlur={() => handleBlur('confirmPassword')}
          />

          <SubmitButton
            isSubmitting={isSubmitting}
            label="Update password"
            loadingLabel="Updating\u2026"
          />
        </form>
      </AuthCard>
    </div>
  );
};

export default ResetPasswordPage;
