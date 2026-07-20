import React from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../../auth/AuthContext';
import { ApiClientError } from '../../../api/client';
import { validateLoginFields } from '../validation';
import { useAuthForm } from '../hooks/useAuthForm';
import Branding from '../components/Branding';
import AuthCard from '../components/AuthCard';
import TextField from '../components/TextField';
import PasswordField from '../components/PasswordField';
import Checkbox from '../components/Checkbox';
import SubmitButton from '../components/SubmitButton';
import AlertBanner from '../components/AlertBanner';

interface LoginFormValues extends Record<string, unknown> {
  email: string;
  password: string;
  rememberMe: boolean;
}

const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const next = searchParams.get('next') ?? '/profile';

  const {
    values,
    errors,
    formError,
    isSubmitting,
    handleChange,
    handleBlur,
    handleSubmit,
  } = useAuthForm<LoginFormValues>({
    // rememberMe defaults to false (AC2: unchecked by default)
    initialValues: { email: '', password: '', rememberMe: false },
    validate: validateLoginFields,
    onSubmit: async (vals) => {
      try {
        await login({
          email: vals.email,
          password: vals.password,
          // Pass rememberMe through so the backend can set extended TTL (AC3)
          rememberMe: vals.rememberMe as boolean,
        });
        navigate(next, { replace: true });
      } catch (err: unknown) {
        if (err instanceof ApiClientError) {
          throw new Error(err.message);
        }
        throw err;
      }
    },
  });

  return (
    <div className="auth-page">
      <Branding tagline="Sign in to continue" />
      <AuthCard
        title="Sign in"
        subtitle="Welcome back. Enter your details."
        footer={
          <>
            Don&apos;t have an account?{' '}
            <Link className="auth-link" to="/register">
              Create one
            </Link>
          </>
        }
      >
        <form onSubmit={handleSubmit} noValidate>
          {formError && <AlertBanner variant="error" message={formError} />}

          <TextField
            id="login-email"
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
            id="login-password"
            label="Password"
            value={values.password}
            placeholder="Your password"
            hasError={Boolean(errors.password)}
            errorMessage={errors.password}
            autoComplete="current-password"
            disabled={isSubmitting}
            onChange={(val) => handleChange('password', val)}
            onBlur={() => handleBlur('password')}
          />

          {/* Remember me row with forgot-password link (AC1) */}
          <div className="auth-row-between">
            <Checkbox
              id="login-rememberMe"
              checked={values.rememberMe as boolean}
              disabled={isSubmitting}
              onChange={(checked) => handleChange('rememberMe', checked)}
            >
              Remember me
            </Checkbox>
            <Link className="auth-link" to="/forgot-password">
              Forgot password?
            </Link>
          </div>

          <SubmitButton
            isSubmitting={isSubmitting}
            label="Sign in"
            loadingLabel="Signing in…"
          />
        </form>
      </AuthCard>
    </div>
  );
};

export default LoginPage;
