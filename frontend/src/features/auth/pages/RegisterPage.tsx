import React, { useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../../auth/AuthContext';
import { ApiClientError } from '../../../api/client';
import { validateRegisterFields } from '../validation';
import { useAuthForm } from '../hooks/useAuthForm';
import Branding from '../components/Branding';
import AuthCard from '../components/AuthCard';
import TextField from '../components/TextField';
import PasswordField from '../components/PasswordField';
import PasswordStrengthMeter from '../components/PasswordStrengthMeter';
import Checkbox from '../components/Checkbox';
import SubmitButton from '../components/SubmitButton';
import AlertBanner from '../components/AlertBanner';

interface RegisterFormValues extends Record<string, unknown> {
  fullName: string;
  email: string;
  password: string;
  confirmPassword: string;
  acceptTerms: boolean;
}

const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();

  const {
    values,
    errors,
    formError,
    isSubmitting,
    handleChange,
    handleBlur,
    handleSubmit,
    setFormError,
  } = useAuthForm<RegisterFormValues>({
    initialValues: {
      fullName: '',
      email: '',
      password: '',
      confirmPassword: '',
      acceptTerms: false,
    },
    validate: validateRegisterFields,
    onSubmit: async (vals) => {
      try {
        await register({
          fullName: vals.fullName,
          email: vals.email,
          password: vals.password,
          confirmPassword: vals.confirmPassword,
          acceptTerms: vals.acceptTerms,
        });
        navigate('/profile', { replace: true });
      } catch (err: unknown) {
        if (err instanceof ApiClientError) {
          if (err.code === 'EMAIL_TAKEN') {
            throw new Error('That email is already registered.');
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

  return (
    <div className="auth-page">
      <Branding tagline="Create your account" />
      <AuthCard
        title="Create account"
        subtitle="It only takes a minute."
        footer={
          <>
            Already have an account?{' '}
            <Link className="auth-link" to="/login">
              Sign in
            </Link>
          </>
        }
      >
        <form onSubmit={handleSubmit} noValidate>
          {formError && <AlertBanner variant="error" message={formError} />}

          <TextField
            id="register-fullName"
            label="Full name"
            type="text"
            value={values.fullName}
            placeholder="Ada Lovelace"
            hasError={Boolean(errors.fullName)}
            errorMessage={errors.fullName}
            autoComplete="name"
            disabled={isSubmitting}
            onChange={(val) => handleChange('fullName', val)}
            onBlur={() => handleBlur('fullName')}
          />

          <TextField
            id="register-email"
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

          <PasswordField
            id="register-password"
            label="Password"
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
            id="register-confirmPassword"
            label="Confirm password"
            value={values.confirmPassword}
            placeholder="Re-enter your password"
            hasError={Boolean(errors.confirmPassword)}
            errorMessage={errors.confirmPassword}
            autoComplete="new-password"
            disabled={isSubmitting}
            onChange={(val) => handleChange('confirmPassword', val)}
            onBlur={() => handleBlur('confirmPassword')}
          />

          <Checkbox
            id="register-acceptTerms"
            checked={values.acceptTerms}
            disabled={isSubmitting}
            onChange={(checked) => handleChange('acceptTerms', checked)}
          >
            I accept the{' '}
            <a
              className="auth-link"
              href="#"
              target="_blank"
              rel="noopener noreferrer"
            >
              Terms
            </a>
          </Checkbox>

          {errors.acceptTerms && (
            <p
              className="auth-field__error"
              role="alert"
              style={{ marginTop: '-0.5rem', marginBottom: '1rem' }}
            >
              {errors.acceptTerms}
            </p>
          )}

          <SubmitButton
            isSubmitting={isSubmitting}
            label="Create account"
            loadingLabel="Creating account…"
          />
        </form>
      </AuthCard>
    </div>
  );
};

export default RegisterPage;
