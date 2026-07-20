import React from 'react';
import { Link } from 'react-router-dom';
import { validateForgotPasswordFields } from '../validation';
import { useAuthForm } from '../hooks/useAuthForm';
import * as authApi from '../../../api/auth';
import Branding from '../components/Branding';
import AuthCard from '../components/AuthCard';
import TextField from '../components/TextField';
import SubmitButton from '../components/SubmitButton';
import AlertBanner from '../components/AlertBanner';

interface ForgotFormValues extends Record<string, unknown> {
  email: string;
}

const ForgotPasswordPage: React.FC = () => {
  const { values, errors, status, isSubmitting, handleChange, handleBlur, handleSubmit } =
    useAuthForm<ForgotFormValues>({
      initialValues: { email: '' },
      validate: validateForgotPasswordFields,
      onSubmit: async (vals) => {
        // Always succeeds visually (enumeration-safe)
        await authApi.forgotPassword({ email: vals.email });
      },
    });

  const isSuccess = status === 'success';

  return (
    <div className="auth-page">
      <Branding />
      <AuthCard
        title={isSuccess ? 'Check your inbox' : 'Reset your password'}
        subtitle={!isSuccess ? "Enter your email and we'll send you a reset link." : undefined}
        footer={
          <Link className="auth-link" to="/login">
            Back to sign in
          </Link>
        }
      >
        <form onSubmit={handleSubmit} noValidate>
          {isSuccess && (
            <AlertBanner
              variant="success"
              message="If an account exists for that email, a reset link is on its way."
            />
          )}

          {!isSuccess && (
            <TextField
              id="forgot-email"
              label="Email"
              type="email"
              value={values.email}
              placeholder="you@example.com"
              hasError={Boolean(errors.email)}
              errorMessage={errors.email}
              autoComplete="email"
              onChange={(val) => handleChange('email', val)}
              onBlur={() => handleBlur('email')}
            />
          )}

          <button
            type="submit"
            className={isSuccess ? 'auth-btn-secondary' : 'auth-submit-btn'}
            disabled={isSubmitting || isSuccess}
            aria-busy={isSubmitting}
          >
            {isSubmitting ? 'Sending…' : 'Send reset link'}
          </button>
        </form>
      </AuthCard>
    </div>
  );
};

export default ForgotPasswordPage;
