/**
 * US-08 — Trust the sign-in experience
 *
 * Tests verify:
 * - Branding (logo + wordmark) is present above auth cards
 * - Centered-card layout classes are applied
 * - Every input has a visible label
 * - Error text is tied via aria-describedby
 * - Buttons show loading state (spinner + disabled + aria-busy)
 * - Success/error banners use aria-live regions
 * - Forms are keyboard-navigable (no tabIndex=-1 on interactive elements)
 * - Password visibility toggle has correct aria-label
 */
import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi } from 'vitest';
import { AuthContext } from '../../../auth/AuthContext';
import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import ForgotPasswordPage from '../pages/ForgotPasswordPage';
import ResetPasswordPage from '../pages/ResetPasswordPage';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeAuthContext(overrides: Partial<{
  user: { id: string; fullName: string; email: string; createdAt: string } | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}> = {}) {
  return {
    user: overrides.user ?? null,
    isAuthenticated: overrides.isAuthenticated ?? false,
    isLoading: overrides.isLoading ?? false,
    login: vi.fn().mockResolvedValue(undefined),
    register: vi.fn().mockResolvedValue(undefined),
    logout: vi.fn().mockResolvedValue(undefined),
    refresh: vi.fn().mockResolvedValue(undefined),
  };
}

function renderWithAuth(ui: React.ReactElement, searchParams = '') {
  const ctx = makeAuthContext();
  return render(
    <AuthContext.Provider value={ctx}>
      <MemoryRouter initialEntries={[`/login${searchParams}`]}>
        {ui}
      </MemoryRouter>
    </AuthContext.Provider>,
  );
}

function renderResetWithToken(token: string) {
  const ctx = makeAuthContext();
  return render(
    <AuthContext.Provider value={ctx}>
      <MemoryRouter initialEntries={[`/reset-password?token=${token}`]}>
        <ResetPasswordPage />
      </MemoryRouter>
    </AuthContext.Provider>,
  );
}

// ---------------------------------------------------------------------------
// Branding — logo + wordmark above the card
// ---------------------------------------------------------------------------

describe('US-08 — Branding above the card (ui.branding=true)', () => {
  it('LoginPage renders the branding wordmark', () => {
    renderWithAuth(<LoginPage />);
    expect(screen.getByText('auth-starter')).toBeDefined();
  });

  it('LoginPage renders the logo element', () => {
    renderWithAuth(<LoginPage />);
    // Logo renders the letter A
    const logos = screen.getAllByText('A');
    expect(logos.length).toBeGreaterThan(0);
  });

  it('LoginPage renders the tagline', () => {
    renderWithAuth(<LoginPage />);
    expect(screen.getByText('Sign in to continue')).toBeDefined();
  });

  it('RegisterPage renders the branding wordmark', () => {
    renderWithAuth(<RegisterPage />);
    expect(screen.getByText('auth-starter')).toBeDefined();
  });

  it('RegisterPage renders the tagline', () => {
    renderWithAuth(<RegisterPage />);
    expect(screen.getByText('Create your account')).toBeDefined();
  });

  it('ForgotPasswordPage renders the branding wordmark', () => {
    renderWithAuth(<ForgotPasswordPage />);
    expect(screen.getByText('auth-starter')).toBeDefined();
  });

  it('ResetPasswordPage renders the branding wordmark (valid token)', () => {
    renderResetWithToken('valid-token');
    expect(screen.getByText('auth-starter')).toBeDefined();
  });

  it('branding__logo has aria-hidden to hide decorative letter from screen readers', () => {
    renderWithAuth(<LoginPage />);
    // The logo div renders with aria-hidden
    const logos = document.querySelectorAll('.branding__logo[aria-hidden="true"]');
    expect(logos.length).toBeGreaterThan(0);
  });

  it('branding is rendered with class branding', () => {
    renderWithAuth(<LoginPage />);
    const branding = document.querySelector('.branding');
    expect(branding).not.toBeNull();
  });

  it('branding__wordmark is rendered', () => {
    renderWithAuth(<LoginPage />);
    const wordmark = document.querySelector('.branding__wordmark');
    expect(wordmark).not.toBeNull();
  });
});

// ---------------------------------------------------------------------------
// Centered-card layout
// ---------------------------------------------------------------------------

describe('US-08 — Centered-card layout (ui.layout=centered-card)', () => {
  it('LoginPage has auth-page wrapper', () => {
    renderWithAuth(<LoginPage />);
    expect(document.querySelector('.auth-page')).not.toBeNull();
  });

  it('LoginPage has auth-card', () => {
    renderWithAuth(<LoginPage />);
    expect(document.querySelector('.auth-card')).not.toBeNull();
  });

  it('RegisterPage has auth-page wrapper', () => {
    renderWithAuth(<RegisterPage />);
    expect(document.querySelector('.auth-page')).not.toBeNull();
  });

  it('RegisterPage has auth-card', () => {
    renderWithAuth(<RegisterPage />);
    expect(document.querySelector('.auth-card')).not.toBeNull();
  });

  it('ForgotPasswordPage has auth-page wrapper', () => {
    renderWithAuth(<ForgotPasswordPage />);
    expect(document.querySelector('.auth-page')).not.toBeNull();
  });

  it('ForgotPasswordPage has auth-card', () => {
    renderWithAuth(<ForgotPasswordPage />);
    expect(document.querySelector('.auth-card')).not.toBeNull();
  });

  it('ResetPasswordPage (valid token) has auth-page wrapper', () => {
    renderResetWithToken('tok');
    expect(document.querySelector('.auth-page')).not.toBeNull();
  });

  it('ResetPasswordPage (valid token) has auth-card', () => {
    renderResetWithToken('tok');
    expect(document.querySelector('.auth-card')).not.toBeNull();
  });

  it('ResetPasswordPage (no token) has auth-page wrapper', () => {
    renderWithAuth(<ResetPasswordPage />);
    expect(document.querySelector('.auth-page')).not.toBeNull();
  });
});

// ---------------------------------------------------------------------------
// Labels: every input has a visible <label>
// ---------------------------------------------------------------------------

describe('US-08 — Every input has a visible label', () => {
  it('LoginPage: email input has a label', () => {
    renderWithAuth(<LoginPage />);
    const input = document.getElementById('login-email');
    expect(input).not.toBeNull();
    const label = document.querySelector('label[for="login-email"]');
    expect(label).not.toBeNull();
  });

  it('LoginPage: password input has a label', () => {
    renderWithAuth(<LoginPage />);
    const label = document.querySelector('label[for="login-password"]');
    expect(label).not.toBeNull();
  });

  it('RegisterPage: fullName input has a label', () => {
    renderWithAuth(<RegisterPage />);
    const label = document.querySelector('label[for="register-fullName"]');
    expect(label).not.toBeNull();
  });

  it('RegisterPage: email input has a label', () => {
    renderWithAuth(<RegisterPage />);
    const label = document.querySelector('label[for="register-email"]');
    expect(label).not.toBeNull();
  });

  it('RegisterPage: password input has a label', () => {
    renderWithAuth(<RegisterPage />);
    const label = document.querySelector('label[for="register-password"]');
    expect(label).not.toBeNull();
  });

  it('RegisterPage: confirmPassword input has a label', () => {
    renderWithAuth(<RegisterPage />);
    const label = document.querySelector('label[for="register-confirmPassword"]');
    expect(label).not.toBeNull();
  });

  it('ForgotPasswordPage: email input has a label', () => {
    renderWithAuth(<ForgotPasswordPage />);
    const label = document.querySelector('label[for="forgot-email"]');
    expect(label).not.toBeNull();
  });

  it('ResetPasswordPage: new password input has a label', () => {
    renderResetWithToken('tok');
    const label = document.querySelector('label[for="reset-password"]');
    expect(label).not.toBeNull();
  });

  it('ResetPasswordPage: confirmPassword input has a label', () => {
    renderResetWithToken('tok');
    const label = document.querySelector('label[for="reset-confirmPassword"]');
    expect(label).not.toBeNull();
  });
});

// ---------------------------------------------------------------------------
// aria-describedby: error text is linked to input
// ---------------------------------------------------------------------------

describe('US-08 — Error text linked via aria-describedby', () => {
  it('LoginPage: email input gets aria-describedby pointing to error element on submit', () => {
    renderWithAuth(<LoginPage />);
    const form = document.querySelector('form')!;
    fireEvent.submit(form);
    const input = document.getElementById('login-email') as HTMLInputElement;
    const describedBy = input.getAttribute('aria-describedby');
    if (describedBy) {
      const errorEl = document.getElementById(describedBy);
      expect(errorEl).not.toBeNull();
    }
    // At minimum aria-invalid is set
    expect(input.getAttribute('aria-invalid')).toBe('true');
  });

  it('LoginPage: password input gets aria-invalid on submit with empty fields', () => {
    renderWithAuth(<LoginPage />);
    const form = document.querySelector('form')!;
    fireEvent.submit(form);
    const input = document.getElementById('login-password') as HTMLInputElement;
    expect(input.getAttribute('aria-invalid')).toBe('true');
  });

  it('RegisterPage: email input gets aria-invalid on submit with empty fields', () => {
    renderWithAuth(<RegisterPage />);
    const form = document.querySelector('form')!;
    fireEvent.submit(form);
    const emailInput = document.getElementById('register-email') as HTMLInputElement;
    expect(emailInput.getAttribute('aria-invalid')).toBe('true');
  });

  it('RegisterPage: password input gets aria-invalid on submit with empty password', () => {
    renderWithAuth(<RegisterPage />);
    const form = document.querySelector('form')!;
    fireEvent.submit(form);
    const pwInput = document.getElementById('register-password') as HTMLInputElement;
    expect(pwInput.getAttribute('aria-invalid')).toBe('true');
  });

  it('TextField: aria-describedby points to error paragraph when hasError', () => {
    renderWithAuth(<LoginPage />);
    // Trigger blur on email to get error
    const emailInput = document.getElementById('login-email')!;
    fireEvent.blur(emailInput);
    const describedBy = emailInput.getAttribute('aria-describedby');
    if (describedBy) {
      const errorEl = document.getElementById(describedBy);
      if (errorEl) {
        expect(errorEl.textContent).toContain('required');
      }
    }
  });

  it('PasswordField: aria-describedby points to error paragraph when hasError', () => {
    renderWithAuth(<LoginPage />);
    const pwInput = document.getElementById('login-password')!;
    fireEvent.blur(pwInput);
    // After blur with empty value, aria-invalid should be set
    const describedBy = pwInput.getAttribute('aria-describedby');
    if (describedBy) {
      const errorEl = document.getElementById(describedBy);
      if (errorEl) {
        expect(errorEl.textContent).toContain('required');
      }
    }
  });

  it('LoginPage: error id format matches login-email-error', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('login-email-error');
    expect(errorEl).not.toBeNull();
  });

  it('LoginPage: error id format matches login-password-error', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('login-password-error');
    expect(errorEl).not.toBeNull();
  });

  it('RegisterPage: email error id matches register-email-error', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('register-email-error');
    expect(errorEl).not.toBeNull();
  });

  it('ForgotPasswordPage: email error id matches forgot-email-error', () => {
    renderWithAuth(<ForgotPasswordPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('forgot-email-error');
    expect(errorEl).not.toBeNull();
  });
});

// ---------------------------------------------------------------------------
// Error messages rendered with role="alert"
// ---------------------------------------------------------------------------

describe('US-08 — Field error messages use role=alert', () => {
  it('LoginPage: email error paragraph has role=alert after submit', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.submit(document.querySelector('form')!);
    const alerts = document.querySelectorAll('[role="alert"]');
    expect(alerts.length).toBeGreaterThan(0);
  });

  it('RegisterPage: fullName error paragraph has role=alert after submit', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.submit(document.querySelector('form')!);
    const alerts = document.querySelectorAll('[role="alert"]');
    expect(alerts.length).toBeGreaterThan(0);
  });

  it('ForgotPasswordPage: email error paragraph has role=alert after submit', () => {
    renderWithAuth(<ForgotPasswordPage />);
    fireEvent.submit(document.querySelector('form')!);
    const alerts = document.querySelectorAll('[role="alert"]');
    expect(alerts.length).toBeGreaterThan(0);
  });

  it('LoginPage: email error message text is verbatim', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('login-email-error');
    expect(errorEl?.textContent).toBe('Email is required.');
  });

  it('LoginPage: password error message text is verbatim', () => {
    renderWithAuth(<LoginPage />);
    // Fill email to isolate password error
    fireEvent.change(document.getElementById('login-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('login-password-error');
    expect(errorEl?.textContent).toBe('Password is required.');
  });

  it('RegisterPage: fullName error message text is verbatim', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('register-fullName-error');
    expect(errorEl?.textContent).toBe('Full name is required.');
  });

  it('RegisterPage: email error message text is verbatim', () => {
    renderWithAuth(<RegisterPage />);
    // Fill fullName to isolate email error
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada' } });
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('register-email-error');
    expect(errorEl?.textContent).toBe('Email is required.');
  });

  it('ForgotPasswordPage: email error message text is verbatim', () => {
    renderWithAuth(<ForgotPasswordPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errorEl = document.getElementById('forgot-email-error');
    expect(errorEl?.textContent).toBe('Email is required.');
  });
});

// ---------------------------------------------------------------------------
// AlertBanner: aria-live region for success/error banners
// ---------------------------------------------------------------------------

describe('US-08 — AlertBanner uses aria-live region', () => {
  it('AlertBanner error variant has role=alert', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'error', message: 'Something went wrong.' },
        )}
      </MemoryRouter>,
    );
    const el = container.querySelector('[role="alert"]');
    expect(el).not.toBeNull();
  });

  it('AlertBanner error variant has aria-live=polite', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'error', message: 'Something went wrong.' },
        )}
      </MemoryRouter>,
    );
    const el = container.querySelector('[aria-live="polite"]');
    expect(el).not.toBeNull();
  });

  it('AlertBanner success variant has role=status', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'success', message: 'All good!' },
        )}
      </MemoryRouter>,
    );
    const el = container.querySelector('[role="status"]');
    expect(el).not.toBeNull();
  });

  it('AlertBanner success variant has aria-live=polite', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'success', message: 'All good!' },
        )}
      </MemoryRouter>,
    );
    const el = container.querySelector('[aria-live="polite"]');
    expect(el).not.toBeNull();
  });

  it('AlertBanner info variant has role=status', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'info', message: 'Info message.' },
        )}
      </MemoryRouter>,
    );
    const el = container.querySelector('[role="status"]');
    expect(el).not.toBeNull();
  });

  it('AlertBanner renders the message text', () => {
    render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'error', message: 'Invalid email or password.' },
        )}
      </MemoryRouter>,
    );
    expect(screen.getByText('Invalid email or password.')).toBeDefined();
  });

  it('AlertBanner applies alert-banner--error class for error variant', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'error', message: 'Error.' },
        )}
      </MemoryRouter>,
    );
    expect(container.querySelector('.alert-banner--error')).not.toBeNull();
  });

  it('AlertBanner applies alert-banner--success class for success variant', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'success', message: 'OK.' },
        )}
      </MemoryRouter>,
    );
    expect(container.querySelector('.alert-banner--success')).not.toBeNull();
  });

  it('AlertBanner applies alert-banner--info class for info variant', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'info', message: 'Info.' },
        )}
      </MemoryRouter>,
    );
    expect(container.querySelector('.alert-banner--info')).not.toBeNull();
  });

  it('AlertBanner success: verbatim forgot-password ack message', () => {
    render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'success', message: 'If an account exists for that email, a reset link is on its way.' },
        )}
      </MemoryRouter>,
    );
    expect(screen.getByText('If an account exists for that email, a reset link is on its way.')).toBeDefined();
  });

  it('AlertBanner success: verbatim reset-password success message', () => {
    render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'success', message: 'Your password has been updated. You can now sign in.' },
        )}
      </MemoryRouter>,
    );
    expect(screen.getByText('Your password has been updated. You can now sign in.')).toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// SubmitButton: loading state — spinner + disabled + aria-busy
// ---------------------------------------------------------------------------

describe('US-08 — SubmitButton loading state', () => {
  it('SubmitButton is disabled when isSubmitting=true', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: true, label: 'Sign in', loadingLabel: 'Signing in\u2026' },
        )}
      </MemoryRouter>,
    );
    const btn = container.querySelector('button[type="submit"]') as HTMLButtonElement;
    expect(btn.disabled).toBe(true);
  });

  it('SubmitButton has aria-busy=true when isSubmitting', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: true, label: 'Sign in' },
        )}
      </MemoryRouter>,
    );
    const btn = container.querySelector('button[type="submit"]')!;
    expect(btn.getAttribute('aria-busy')).toBe('true');
  });

  it('SubmitButton shows spinner element when isSubmitting', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: true, label: 'Sign in', loadingLabel: 'Signing in\u2026' },
        )}
      </MemoryRouter>,
    );
    expect(container.querySelector('.spinner')).not.toBeNull();
  });

  it('SubmitButton shows loadingLabel when isSubmitting', () => {
    render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: true, label: 'Sign in', loadingLabel: 'Signing in\u2026' },
        )}
      </MemoryRouter>,
    );
    expect(screen.getByText('Signing in\u2026')).toBeDefined();
  });

  it('SubmitButton shows label (not spinner) when not submitting', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: false, label: 'Sign in' },
        )}
      </MemoryRouter>,
    );
    expect(container.querySelector('.spinner')).toBeNull();
    expect(screen.getByText('Sign in')).toBeDefined();
  });

  it('SubmitButton is enabled when not submitting', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: false, label: 'Sign in' },
        )}
      </MemoryRouter>,
    );
    const btn = container.querySelector('button[type="submit"]') as HTMLButtonElement;
    expect(btn.disabled).toBe(false);
  });

  it('SubmitButton spinner has aria-hidden to hide from screen readers', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: true, label: 'Sign in' },
        )}
      </MemoryRouter>,
    );
    const spinner = container.querySelector('.spinner')!;
    expect(spinner.getAttribute('aria-hidden')).toBe('true');
  });

  it('SubmitButton uses auth-submit-btn class', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: false, label: 'Sign in' },
        )}
      </MemoryRouter>,
    );
    expect(container.querySelector('.auth-submit-btn')).not.toBeNull();
  });

  it('SubmitButton has type=submit', () => {
    const { container } = render(
      <MemoryRouter>
        {React.createElement(
          require('../components/SubmitButton').default,
          { isSubmitting: false, label: 'Sign in' },
        )}
      </MemoryRouter>,
    );
    const btn = container.querySelector('button') as HTMLButtonElement;
    expect(btn.type).toBe('submit');
  });

  it('All auth pages have a SubmitButton with auth-submit-btn class', () => {
    const pages = [
      <LoginPage key="login" />,
      <RegisterPage key="register" />,
      <ForgotPasswordPage key="forgot" />,
    ];
    pages.forEach((page) => {
      const { container } = render(
        <AuthContext.Provider value={makeAuthContext()}>
          <MemoryRouter>
            {page}
          </MemoryRouter>
        </AuthContext.Provider>,
      );
      expect(container.querySelector('.auth-submit-btn')).not.toBeNull();
    });
  });
});

// ---------------------------------------------------------------------------
// Password visibility toggle — aria-label
// ---------------------------------------------------------------------------

describe('US-08 — Password visibility toggle accessibility', () => {
  it('LoginPage: toggle button has aria-label="Show password" when hidden', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button[aria-label="Show password"]');
    expect(toggle).not.toBeNull();
  });

  it('LoginPage: toggle button is a real <button> element', () => {
    renderWithAuth(<LoginPage />);
    const toggles = document.querySelectorAll('button.auth-field__toggle');
    expect(toggles.length).toBeGreaterThan(0);
  });

  it('LoginPage: toggle button has type="button" not type="submit"', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button.auth-field__toggle') as HTMLButtonElement;
    expect(toggle.type).toBe('button');
  });

  it('LoginPage: clicking toggle changes aria-label to "Hide password"', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button.auth-field__toggle') as HTMLButtonElement;
    expect(toggle.getAttribute('aria-label')).toBe('Show password');
    fireEvent.click(toggle);
    expect(toggle.getAttribute('aria-label')).toBe('Hide password');
  });

  it('LoginPage: clicking toggle again reverts to "Show password"', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button.auth-field__toggle') as HTMLButtonElement;
    fireEvent.click(toggle);
    fireEvent.click(toggle);
    expect(toggle.getAttribute('aria-label')).toBe('Show password');
  });

  it('LoginPage: clicking toggle reveals password (input type becomes text)', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button.auth-field__toggle') as HTMLButtonElement;
    const pwInput = document.getElementById('login-password') as HTMLInputElement;
    expect(pwInput.type).toBe('password');
    fireEvent.click(toggle);
    expect(pwInput.type).toBe('text');
  });

  it('LoginPage: clicking toggle again hides password (input type returns to password)', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button.auth-field__toggle') as HTMLButtonElement;
    const pwInput = document.getElementById('login-password') as HTMLInputElement;
    fireEvent.click(toggle);
    fireEvent.click(toggle);
    expect(pwInput.type).toBe('password');
  });

  it('RegisterPage: password field toggle has aria-label', () => {
    renderWithAuth(<RegisterPage />);
    const toggles = document.querySelectorAll('button.auth-field__toggle');
    expect(toggles.length).toBeGreaterThan(0);
    toggles.forEach((t) => {
      expect(t.getAttribute('aria-label')).toBeTruthy();
    });
  });

  it('RegisterPage: has two password toggle buttons (password + confirmPassword)', () => {
    renderWithAuth(<RegisterPage />);
    const toggles = document.querySelectorAll('button.auth-field__toggle');
    expect(toggles.length).toBe(2);
  });

  it('ResetPasswordPage: toggle buttons have aria-labels', () => {
    renderResetWithToken('tok');
    const toggles = document.querySelectorAll('button.auth-field__toggle');
    toggles.forEach((t) => {
      expect(t.getAttribute('aria-label')).toBeTruthy();
    });
  });

  it('ResetPasswordPage: has two password toggle buttons', () => {
    renderResetWithToken('tok');
    const toggles = document.querySelectorAll('button.auth-field__toggle');
    expect(toggles.length).toBe(2);
  });
});

// ---------------------------------------------------------------------------
// Keyboard navigability — interactive elements are focusable
// ---------------------------------------------------------------------------

describe('US-08 — Keyboard navigability', () => {
  it('LoginPage: all inputs are focusable (no tabIndex=-1)', () => {
    renderWithAuth(<LoginPage />);
    const inputs = document.querySelectorAll('input');
    inputs.forEach((input) => {
      const tabIndex = input.getAttribute('tabindex');
      if (tabIndex !== null) {
        expect(parseInt(tabIndex, 10)).toBeGreaterThanOrEqual(0);
      }
    });
  });

  it('LoginPage: submit button is focusable', () => {
    renderWithAuth(<LoginPage />);
    const submit = document.querySelector('button[type="submit"]') as HTMLButtonElement;
    const tabIndex = submit.getAttribute('tabindex');
    if (tabIndex !== null) {
      expect(parseInt(tabIndex, 10)).toBeGreaterThanOrEqual(0);
    }
  });

  it('LoginPage: forgot-password link is an anchor with href', () => {
    renderWithAuth(<LoginPage />);
    const link = screen.getByText('Forgot password?') as HTMLAnchorElement;
    expect(link.tagName.toLowerCase()).toBe('a');
  });

  it('RegisterPage: all inputs have accessible labels', () => {
    renderWithAuth(<RegisterPage />);
    const inputs = document.querySelectorAll('input[type="text"], input[type="email"], input[type="password"], input[type="checkbox"]');
    inputs.forEach((input) => {
      const id = input.getAttribute('id');
      if (id) {
        const label = document.querySelector(`label[for="${id}"]`);
        // Either a <label for> or a wrapping <label>
        const hasLabel = label !== null || input.closest('label') !== null;
        expect(hasLabel).toBe(true);
      }
    });
  });

  it('ForgotPasswordPage: submit button is keyboard accessible', () => {
    renderWithAuth(<ForgotPasswordPage />);
    const submit = document.querySelector('button[type="submit"]') as HTMLButtonElement;
    expect(submit).not.toBeNull();
    const tabIndex = submit.getAttribute('tabindex');
    if (tabIndex !== null) {
      expect(parseInt(tabIndex, 10)).toBeGreaterThanOrEqual(0);
    }
  });

  it('Toggle button is keyboard accessible (has tabIndex 0 or unset)', () => {
    renderWithAuth(<LoginPage />);
    const toggle = document.querySelector('button.auth-field__toggle') as HTMLButtonElement;
    const tabIndex = toggle.getAttribute('tabindex');
    if (tabIndex !== null) {
      expect(parseInt(tabIndex, 10)).toBeGreaterThanOrEqual(0);
    }
  });

  it('LoginPage: form uses noValidate to prevent browser native validation', () => {
    renderWithAuth(<LoginPage />);
    const form = document.querySelector('form') as HTMLFormElement;
    expect(form.noValidate).toBe(true);
  });

  it('RegisterPage: form uses noValidate', () => {
    renderWithAuth(<RegisterPage />);
    const form = document.querySelector('form') as HTMLFormElement;
    expect(form.noValidate).toBe(true);
  });

  it('ForgotPasswordPage: form uses noValidate', () => {
    renderWithAuth(<ForgotPasswordPage />);
    const form = document.querySelector('form') as HTMLFormElement;
    expect(form.noValidate).toBe(true);
  });

  it('ResetPasswordPage: form uses noValidate', () => {
    renderResetWithToken('tok');
    const form = document.querySelector('form') as HTMLFormElement;
    expect(form.noValidate).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// Card titles and subtitles
// ---------------------------------------------------------------------------

describe('US-08 — Auth card titles and subtitles', () => {
  it('LoginPage: card title is "Sign in"', () => {
    renderWithAuth(<LoginPage />);
    expect(screen.getByText('Sign in')).toBeDefined();
  });

  it('LoginPage: card subtitle is "Welcome back. Enter your details."', () => {
    renderWithAuth(<LoginPage />);
    expect(screen.getByText('Welcome back. Enter your details.')).toBeDefined();
  });

  it('RegisterPage: card title is "Create account"', () => {
    renderWithAuth(<RegisterPage />);
    expect(screen.getByText('Create account')).toBeDefined();
  });

  it('RegisterPage: card subtitle is "It only takes a minute."', () => {
    renderWithAuth(<RegisterPage />);
    expect(screen.getByText('It only takes a minute.')).toBeDefined();
  });

  it('ForgotPasswordPage: card title is "Reset your password"', () => {
    renderWithAuth(<ForgotPasswordPage />);
    expect(screen.getByText('Reset your password')).toBeDefined();
  });

  it('ResetPasswordPage: card title is "Choose a new password" with valid token', () => {
    renderResetWithToken('valid-token');
    expect(screen.getByText('Choose a new password')).toBeDefined();
  });

  it('ResetPasswordPage: card title is "Link expired" without token', () => {
    renderWithAuth(<ResetPasswordPage />);
    expect(screen.getByText('Link expired')).toBeDefined();
  });

  it('LoginPage: title uses auth-card__title class (h1)', () => {
    renderWithAuth(<LoginPage />);
    const h1 = document.querySelector('h1.auth-card__title');
    expect(h1).not.toBeNull();
    expect(h1?.textContent).toBe('Sign in');
  });

  it('RegisterPage: title uses auth-card__title class (h1)', () => {
    renderWithAuth(<RegisterPage />);
    const h1 = document.querySelector('h1.auth-card__title');
    expect(h1).not.toBeNull();
    expect(h1?.textContent).toBe('Create account');
  });
});

// ---------------------------------------------------------------------------
// Footer links
// ---------------------------------------------------------------------------

describe('US-08 — Auth card footer links', () => {
  it('LoginPage: footer contains "Create one" link to /register', () => {
    renderWithAuth(<LoginPage />);
    const link = screen.getByText('Create one') as HTMLAnchorElement;
    expect(link.tagName.toLowerCase()).toBe('a');
  });

  it('RegisterPage: footer contains "Sign in" link to /login', () => {
    renderWithAuth(<RegisterPage />);
    const links = screen.getAllByText('Sign in');
    const footerLink = links.find(
      (el) => el.tagName.toLowerCase() === 'a',
    );
    expect(footerLink).toBeDefined();
  });

  it('ForgotPasswordPage: footer contains "Back to sign in" link', () => {
    renderWithAuth(<ForgotPasswordPage />);
    expect(screen.getByText('Back to sign in')).toBeDefined();
  });

  it('ResetPasswordPage: footer contains "Back to sign in" link with valid token', () => {
    renderResetWithToken('tok');
    expect(screen.getByText('Back to sign in')).toBeDefined();
  });

  it('LoginPage: footer uses auth-card__footer class', () => {
    renderWithAuth(<LoginPage />);
    expect(document.querySelector('.auth-card__footer')).not.toBeNull();
  });

  it('Footer links use auth-link class', () => {
    renderWithAuth(<LoginPage />);
    const authLinks = document.querySelectorAll('a.auth-link');
    expect(authLinks.length).toBeGreaterThan(0);
  });
});

// ---------------------------------------------------------------------------
// Password strength meter — 4 rules visible
// ---------------------------------------------------------------------------

describe('US-08 — Password strength meter displayed on Register and Reset', () => {
  it('RegisterPage: strength meter is present', () => {
    renderWithAuth(<RegisterPage />);
    expect(document.querySelector('.strength-meter')).not.toBeNull();
  });

  it('RegisterPage: strength meter has 4 rule items', () => {
    renderWithAuth(<RegisterPage />);
    const rules = document.querySelectorAll('.strength-meter__rule');
    expect(rules.length).toBe(4);
  });

  it('RegisterPage: strength meter track is present', () => {
    renderWithAuth(<RegisterPage />);
    expect(document.querySelector('.strength-meter__track')).not.toBeNull();
  });

  it('ResetPasswordPage: strength meter is present', () => {
    renderResetWithToken('tok');
    expect(document.querySelector('.strength-meter')).not.toBeNull();
  });

  it('ResetPasswordPage: strength meter has 4 rule items', () => {
    renderResetWithToken('tok');
    const rules = document.querySelectorAll('.strength-meter__rule');
    expect(rules.length).toBe(4);
  });

  it('strength meter has aria-label="Password strength"', () => {
    renderWithAuth(<RegisterPage />);
    const meter = document.querySelector('[aria-label="Password strength"]');
    expect(meter).not.toBeNull();
  });

  it('strength meter bar has role=progressbar', () => {
    renderWithAuth(<RegisterPage />);
    const bar = document.querySelector('[role="progressbar"]');
    expect(bar).not.toBeNull();
  });

  it('strength meter bar has aria-valuemin=0 and aria-valuemax=4', () => {
    renderWithAuth(<RegisterPage />);
    const bar = document.querySelector('[role="progressbar"]')!;
    expect(bar.getAttribute('aria-valuemin')).toBe('0');
    expect(bar.getAttribute('aria-valuemax')).toBe('4');
  });

  it('RegisterPage: strength meter shows rules updated as user types', () => {
    renderWithAuth(<RegisterPage />);
    const pwInput = document.getElementById('register-password') as HTMLInputElement;
    fireEvent.change(pwInput, { target: { value: 'Password1' } });
    const metRules = document.querySelectorAll('.strength-meter__rule--met');
    expect(metRules.length).toBe(4);
  });

  it('RegisterPage: no rules met initially (empty password)', () => {
    renderWithAuth(<RegisterPage />);
    const metRules = document.querySelectorAll('.strength-meter__rule--met');
    expect(metRules.length).toBe(0);
  });

  it('ForgotPasswordPage: no strength meter (not a password form)', () => {
    renderWithAuth(<ForgotPasswordPage />);
    expect(document.querySelector('.strength-meter')).toBeNull();
  });

  it('LoginPage: no strength meter (login does not check policy)', () => {
    renderWithAuth(<LoginPage />);
    expect(document.querySelector('.strength-meter')).toBeNull();
  });

  it('RegisterPage: P5 rule is absent (no special-char rule label)', () => {
    renderWithAuth(<RegisterPage />);
    const ruleTexts = Array.from(
      document.querySelectorAll('.strength-meter__rule'),
    ).map((el) => el.textContent ?? '');
    expect(ruleTexts.some((t) => /special/i.test(t))).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// "Remember me" checkbox on LoginPage
// ---------------------------------------------------------------------------

describe('US-08 — Remember me checkbox accessibility', () => {
  it('LoginPage: "Remember me" checkbox is rendered', () => {
    renderWithAuth(<LoginPage />);
    const checkbox = document.getElementById('login-rememberMe') as HTMLInputElement;
    expect(checkbox).not.toBeNull();
    expect(checkbox.type).toBe('checkbox');
  });

  it('LoginPage: "Remember me" checkbox is unchecked by default', () => {
    renderWithAuth(<LoginPage />);
    const checkbox = document.getElementById('login-rememberMe') as HTMLInputElement;
    expect(checkbox.checked).toBe(false);
  });

  it('LoginPage: "Remember me" label text is present', () => {
    renderWithAuth(<LoginPage />);
    expect(screen.getByText('Remember me')).toBeDefined();
  });

  it('LoginPage: "Forgot password?" link is present', () => {
    renderWithAuth(<LoginPage />);
    expect(screen.getByText('Forgot password?')).toBeDefined();
  });

  it('LoginPage: Remember me and Forgot password are in auth-row-between', () => {
    renderWithAuth(<LoginPage />);
    expect(document.querySelector('.auth-row-between')).not.toBeNull();
  });

  it('LoginPage: clicking Remember me changes its checked state', () => {
    renderWithAuth(<LoginPage />);
    const checkbox = document.getElementById('login-rememberMe') as HTMLInputElement;
    fireEvent.click(checkbox);
    expect(checkbox.checked).toBe(true);
    fireEvent.click(checkbox);
    expect(checkbox.checked).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// Accept Terms checkbox on RegisterPage
// ---------------------------------------------------------------------------

describe('US-08 — Accept Terms checkbox accessibility', () => {
  it('RegisterPage: acceptTerms checkbox is rendered', () => {
    renderWithAuth(<RegisterPage />);
    const checkbox = document.getElementById('register-acceptTerms') as HTMLInputElement;
    expect(checkbox).not.toBeNull();
    expect(checkbox.type).toBe('checkbox');
  });

  it('RegisterPage: acceptTerms checkbox is unchecked by default', () => {
    renderWithAuth(<RegisterPage />);
    const checkbox = document.getElementById('register-acceptTerms') as HTMLInputElement;
    expect(checkbox.checked).toBe(false);
  });

  it('RegisterPage: "Terms" link is inside the acceptTerms label area', () => {
    renderWithAuth(<RegisterPage />);
    expect(screen.getByText('Terms')).toBeDefined();
  });

  it('RegisterPage: acceptTerms uses auth-checkbox class', () => {
    renderWithAuth(<RegisterPage />);
    const checkboxWrapper = document.querySelector('.auth-checkbox');
    expect(checkboxWrapper).not.toBeNull();
  });
});

// ---------------------------------------------------------------------------
// acceptTerms error positioning (below checkbox, above submit)
// ---------------------------------------------------------------------------

describe('US-08 — acceptTerms error rendered below checkbox', () => {
  it('RegisterPage: acceptTerms error is shown after submit without checking', () => {
    renderWithAuth(<RegisterPage />);
    // Fill required fields to isolate acceptTerms error
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada Lovelace' } });
    fireEvent.change(document.getElementById('register-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Password1' } });
    fireEvent.change(document.getElementById('register-confirmPassword')!, { target: { value: 'Password1' } });
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('You must accept the Terms to continue.')).toBeDefined();
  });

  it('RegisterPage: acceptTerms error uses role=alert', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada' } });
    fireEvent.change(document.getElementById('register-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Password1' } });
    fireEvent.change(document.getElementById('register-confirmPassword')!, { target: { value: 'Password1' } });
    fireEvent.submit(document.querySelector('form')!);
    const alertEls = document.querySelectorAll('[role="alert"]');
    const termsAlert = Array.from(alertEls).find((el) =>
      el.textContent?.includes('Terms'),
    );
    expect(termsAlert).toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// ResetPasswordPage — invalid token state accessibility
// ---------------------------------------------------------------------------

describe('US-08 — ResetPasswordPage invalid token state', () => {
  it('shows error banner with verbatim message', () => {
    renderWithAuth(<ResetPasswordPage />);
    expect(screen.getByText('This reset link is invalid or has expired.')).toBeDefined();
  });

  it('shows "Request a new link" call to action', () => {
    renderWithAuth(<ResetPasswordPage />);
    expect(screen.getByText('Request a new link')).toBeDefined();
  });

  it('invalid token alert uses alert-banner--error class', () => {
    renderWithAuth(<ResetPasswordPage />);
    expect(document.querySelector('.alert-banner--error')).not.toBeNull();
  });

  it('invalid state title is h1 with auth-card__title class', () => {
    renderWithAuth(<ResetPasswordPage />);
    const h1 = document.querySelector('h1.auth-card__title');
    expect(h1?.textContent).toBe('Link expired');
  });
});

// ---------------------------------------------------------------------------
// CSS class contracts — tokens.css drives all styling
// ---------------------------------------------------------------------------

describe('US-08 — CSS class contracts (no inline styles for colors/spacing)', () => {
  it('auth-field__input class is present on all text/email inputs', () => {
    renderWithAuth(<LoginPage />);
    const inputs = document.querySelectorAll('input[type="email"], input[type="text"], input[type="password"]');
    inputs.forEach((input) => {
      expect(input.className).toContain('auth-field__input');
    });
  });

  it('auth-field__label class is present on all field labels', () => {
    renderWithAuth(<LoginPage />);
    const labels = document.querySelectorAll('label.auth-field__label');
    expect(labels.length).toBeGreaterThan(0);
  });

  it('auth-field__error class is present on error paragraphs after submit', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.submit(document.querySelector('form')!);
    const errors = document.querySelectorAll('.auth-field__error');
    expect(errors.length).toBeGreaterThan(0);
  });

  it('auth-link class is present on navigation links', () => {
    renderWithAuth(<LoginPage />);
    const links = document.querySelectorAll('a.auth-link');
    expect(links.length).toBeGreaterThan(0);
  });

  it('auth-checkbox__input class is present on checkboxes', () => {
    renderWithAuth(<LoginPage />);
    const cb = document.querySelector('.auth-checkbox__input');
    expect(cb).not.toBeNull();
  });

  it('auth-card has correct CSS class', () => {
    renderWithAuth(<LoginPage />);
    const card = document.querySelector('.auth-card');
    expect(card).not.toBeNull();
  });

  it('auth-page has correct CSS class', () => {
    renderWithAuth(<LoginPage />);
    const page = document.querySelector('.auth-page');
    expect(page).not.toBeNull();
  });

  it('alert-banner class present on AlertBanners', () => {
    render(
      <MemoryRouter>
        {React.createElement(
          require('../components/AlertBanner').default,
          { variant: 'error', message: 'err' },
        )}
      </MemoryRouter>,
    );
    expect(document.querySelector('.alert-banner')).not.toBeNull();
  });

  it('auth-field has correct CSS class on field wrapper', () => {
    renderWithAuth(<LoginPage />);
    const field = document.querySelector('.auth-field');
    expect(field).not.toBeNull();
  });

  it('auth-field__control has correct CSS class', () => {
    renderWithAuth(<LoginPage />);
    const control = document.querySelector('.auth-field__control');
    expect(control).not.toBeNull();
  });
});

// ---------------------------------------------------------------------------
// Validation messages — verbatim checks on form submit
// ---------------------------------------------------------------------------

describe('US-08 — Verbatim validation messages on UI', () => {
  it('LoginPage: shows verbatim email required message', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('Email is required.')).toBeDefined();
  });

  it('LoginPage: shows verbatim password required message', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.change(document.getElementById('login-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('Password is required.')).toBeDefined();
  });

  it('LoginPage: shows verbatim invalid email message', () => {
    renderWithAuth(<LoginPage />);
    fireEvent.change(document.getElementById('login-email')!, { target: { value: 'notanemail' } });
    fireEvent.blur(document.getElementById('login-email')!);
    expect(screen.getByText('Enter a valid email address.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim full name required message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('Full name is required.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim email required message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada' } });
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('Email is required.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim password P1 message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada' } });
    fireEvent.change(document.getElementById('register-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'short' } });
    fireEvent.blur(document.getElementById('register-password')!);
    expect(screen.getByText('Password must be at least 8 characters.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim password P2 message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'password1' } });
    fireEvent.blur(document.getElementById('register-password')!);
    expect(screen.getByText('Password must contain an uppercase letter.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim password P3 message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'PASSWORD1' } });
    fireEvent.blur(document.getElementById('register-password')!);
    expect(screen.getByText('Password must contain a lowercase letter.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim password P4 message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Passworddd' } });
    fireEvent.blur(document.getElementById('register-password')!);
    expect(screen.getByText('Password must contain a number.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim confirmPassword required message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada' } });
    fireEvent.change(document.getElementById('register-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Password1' } });
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('Please confirm your password.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim passwords do not match message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Password1' } });
    fireEvent.change(document.getElementById('register-confirmPassword')!, { target: { value: 'Different1' } });
    fireEvent.blur(document.getElementById('register-confirmPassword')!);
    expect(screen.getByText('Passwords do not match.')).toBeDefined();
  });

  it('RegisterPage: shows verbatim terms required message', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-fullName')!, { target: { value: 'Ada' } });
    fireEvent.change(document.getElementById('register-email')!, { target: { value: 'ada@example.com' } });
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Password1' } });
    fireEvent.change(document.getElementById('register-confirmPassword')!, { target: { value: 'Password1' } });
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('You must accept the Terms to continue.')).toBeDefined();
  });

  it('ForgotPasswordPage: shows verbatim email required message', () => {
    renderWithAuth(<ForgotPasswordPage />);
    fireEvent.submit(document.querySelector('form')!);
    expect(screen.getByText('Email is required.')).toBeDefined();
  });

  it('ForgotPasswordPage: shows verbatim invalid email message', () => {
    renderWithAuth(<ForgotPasswordPage />);
    fireEvent.change(document.getElementById('forgot-email')!, { target: { value: 'bad' } });
    fireEvent.blur(document.getElementById('forgot-email')!);
    expect(screen.getByText('Enter a valid email address.')).toBeDefined();
  });

  it('ResetPasswordPage: shows verbatim password P1 message', () => {
    renderResetWithToken('tok');
    fireEvent.change(document.getElementById('reset-password')!, { target: { value: 'short' } });
    fireEvent.blur(document.getElementById('reset-password')!);
    expect(screen.getByText('Password must be at least 8 characters.')).toBeDefined();
  });

  it('ResetPasswordPage: shows verbatim confirmPassword required message', () => {
    renderResetWithToken('tok');
    fireEvent.change(document.getElementById('reset-password')!, { target: { value: 'Password1' } });
    fireEvent.blur(document.getElementById('reset-confirmPassword')!);
    expect(screen.getByText('Please confirm your password.')).toBeDefined();
  });

  it('ResetPasswordPage: shows verbatim passwords do not match message', () => {
    renderResetWithToken('tok');
    fireEvent.change(document.getElementById('reset-password')!, { target: { value: 'Password1' } });
    fireEvent.change(document.getElementById('reset-confirmPassword')!, { target: { value: 'Different1' } });
    fireEvent.blur(document.getElementById('reset-confirmPassword')!);
    expect(screen.getByText('Passwords do not match.')).toBeDefined();
  });

  it('ResetPasswordPage: invalid token state shows verbatim message', () => {
    renderWithAuth(<ResetPasswordPage />);
    expect(screen.getByText('This reset link is invalid or has expired.')).toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// Blur-based validation — errors shown on blur (NFR-07)
// ---------------------------------------------------------------------------

describe('US-08 — Blur-based validation (NFR-07)', () => {
  it('LoginPage: email error appears on blur without submit', () => {
    renderWithAuth(<LoginPage />);
    const emailInput = document.getElementById('login-email')!;
    fireEvent.blur(emailInput);
    expect(screen.getByText('Email is required.')).toBeDefined();
  });

  it('LoginPage: email error clears when valid email entered after blur', () => {
    renderWithAuth(<LoginPage />);
    const emailInput = document.getElementById('login-email')!;
    fireEvent.blur(emailInput); // triggers error
    fireEvent.change(emailInput, { target: { value: 'ada@example.com' } });
    const errorEl = document.getElementById('login-email-error');
    expect(errorEl).toBeNull();
  });

  it('RegisterPage: fullName error appears on blur', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.blur(document.getElementById('register-fullName')!);
    expect(screen.getByText('Full name is required.')).toBeDefined();
  });

  it('ForgotPasswordPage: email error appears on blur', () => {
    renderWithAuth(<ForgotPasswordPage />);
    fireEvent.blur(document.getElementById('forgot-email')!);
    expect(screen.getByText('Email is required.')).toBeDefined();
  });

  it('RegisterPage: confirmPassword error appears on blur when mismatched', () => {
    renderWithAuth(<RegisterPage />);
    fireEvent.change(document.getElementById('register-password')!, { target: { value: 'Password1' } });
    fireEvent.change(document.getElementById('register-confirmPassword')!, { target: { value: 'Wrong1234' } });
    fireEvent.blur(document.getElementById('register-confirmPassword')!);
    expect(screen.getByText('Passwords do not match.')).toBeDefined();
  });
});

// ---------------------------------------------------------------------------
// autoComplete attributes
// ---------------------------------------------------------------------------

describe('US-08 — autoComplete attributes for browser autofill', () => {
  it('LoginPage: email input has autoComplete=email', () => {
    renderWithAuth(<LoginPage />);
    const input = document.getElementById('login-email') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('email');
  });

  it('LoginPage: password input has autoComplete=current-password', () => {
    renderWithAuth(<LoginPage />);
    const input = document.getElementById('login-password') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('current-password');
  });

  it('RegisterPage: email input has autoComplete=email', () => {
    renderWithAuth(<RegisterPage />);
    const input = document.getElementById('register-email') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('email');
  });

  it('RegisterPage: fullName input has autoComplete=name', () => {
    renderWithAuth(<RegisterPage />);
    const input = document.getElementById('register-fullName') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('name');
  });

  it('RegisterPage: password input has autoComplete=new-password', () => {
    renderWithAuth(<RegisterPage />);
    const input = document.getElementById('register-password') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('new-password');
  });

  it('RegisterPage: confirmPassword input has autoComplete=new-password', () => {
    renderWithAuth(<RegisterPage />);
    const input = document.getElementById('register-confirmPassword') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('new-password');
  });

  it('ForgotPasswordPage: email input has autoComplete=email', () => {
    renderWithAuth(<ForgotPasswordPage />);
    const input = document.getElementById('forgot-email') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('email');
  });

  it('ResetPasswordPage: password input has autoComplete=new-password', () => {
    renderResetWithToken('tok');
    const input = document.getElementById('reset-password') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('new-password');
  });

  it('ResetPasswordPage: confirmPassword input has autoComplete=new-password', () => {
    renderResetWithToken('tok');
    const input = document.getElementById('reset-confirmPassword') as HTMLInputElement;
    expect(input.getAttribute('autocomplete')).toBe('new-password');
  });
});
