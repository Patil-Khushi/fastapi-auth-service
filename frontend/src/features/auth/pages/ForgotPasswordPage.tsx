import React from 'react';
import { Link } from 'react-router-dom';
import { validateForgotPasswordFields } from '../validation';
import { useAuthForm } from '../hooks/useAuthForm';
import * as authApi from '../../../api/auth';
import { ApiClientError } from '../../../api/client';
import Branding from '../components/Branding';
import AuthCard from '../components/AuthCard';
import TextField from '../components/TextField';
import SubmitButton from '../components/SubmitButton';
import AlertBanner from '../components/AlertBanner';

interface ForgotFormValues extends Record<string, unknown> {
  email: string;
}

const ForgotPasswordPage: React.FC = () => {
  const { values, errors, status, formError, isSubmitting, handleChange, handleBlur, handleSubmit } =
    useAuthForm<ForgotFormValues>({
      initialValues: { email: '' },
      validate: validateForgotPasswordFields,
      onSubmit: async (vals) => {
        // The API always returns 202 for valid email format, regardless of
        // whether the email is registered (NFR-03 enumeration safety).
        // We always transition to success state on a non-error response.
        try {
          await authApi.forgotPassword({ email: vals.email });
        } catch (err: unknown) {
          // Only propagate non-validation errors; validation errors are
          // caught by the form hook via the validate function.
          if (err instanceof ApiClientError) {
            // VALIDATION_ERROR means our client-side validate missed something;
            // surface the first detail message if present.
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
          {/* Success banner — shown after a 202 response */}
          {isSuccess && (
            <AlertBanner
              variant="success"
              message="If an account exists for that email, a reset link is on its way."
            />
          )}

          {/* Form-level error (e.g. network failure) */}
          {formError && !isSuccess && (
            <AlertBanner variant="error" message={formError} />
          )}

          {/* Email field — hidden once the form has been successfully submitted */}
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
              disabled={isSubmitting}
              onChange={(val) => handleChange('email', val)}
              onBlur={() => handleBlur('email')}
            />
          )}

          {/* Submit button — disabled and styled differently in success state */}
          {!isSuccess ? (
            <SubmitButton
              isSubmitting={isSubmitting}
              label="Send reset link"
              loadingLabel="Sending\u2026"
            />
          ) : (
            <button
              type="button"
              className="auth-btn-secondary"
              disabled
              aria-disabled="true"
            >
              Reset link sent
            </button>
          )}
        </form>
      </AuthCard>
    </div>
  );
};

export default ForgotPasswordPage;
