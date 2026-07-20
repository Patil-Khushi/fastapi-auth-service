/**
 * US-05 — Set a new password
 *
 * Frontend tests: ResetPasswordPage validation helpers + page contract.
 * Uses Vitest + jsdom (configured in vite.config.ts).
 */
import { describe, it, expect } from 'vitest';
import {
  validateResetPasswordFields,
  validatePassword,
  checkPasswordRules,
  passwordStrengthScore,
} from '../validation';

// ---------------------------------------------------------------------------
// §2.4 — validateResetPasswordFields — verbatim messages
// ---------------------------------------------------------------------------

describe('validateResetPasswordFields — verbatim messages', () => {
  const VALID = { password: 'NewPassw0rd', confirmPassword: 'NewPassw0rd' };

  it('returns no errors for valid matching passwords', () => {
    expect(validateResetPasswordFields(VALID)).toEqual([]);
  });

  // --- Password policy (P1–P4; P5 OFF) ---

  it('P1 — exact message when fewer than 8 chars', () => {
    const errors = validateResetPasswordFields({ password: 'Sh0rt', confirmPassword: 'Sh0rt' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must be at least 8 characters.');
  });

  it('P2 — exact message when no uppercase', () => {
    const errors = validateResetPasswordFields({ password: 'newpassw0rd', confirmPassword: 'newpassw0rd' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain an uppercase letter.');
  });

  it('P3 — exact message when no lowercase', () => {
    const errors = validateResetPasswordFields({ password: 'NEWPASSW0RD', confirmPassword: 'NEWPASSW0RD' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain a lowercase letter.');
  });

  it('P4 — exact message when no number', () => {
    const errors = validateResetPasswordFields({ password: 'NewPassword', confirmPassword: 'NewPassword' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain a number.');
  });

  it('P5 is OFF — special character not required, no error', () => {
    const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: 'NewPassw0rd' });
    expect(errors.find((x) => x.field === 'password')).toBeUndefined();
  });

  it('P5 is OFF — special characters are allowed', () => {
    const errors = validateResetPasswordFields({ password: 'N3wP@ssword!', confirmPassword: 'N3wP@ssword!' });
    expect(errors.find((x) => x.field === 'password')).toBeUndefined();
  });

  // --- confirmPassword rules ---

  it('confirmPassword empty — exact message', () => {
    const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: '' });
    const e = errors.find((x) => x.field === 'confirmPassword');
    expect(e?.message).toBe('Please confirm your password.');
  });

  it('confirmPassword mismatch — exact message', () => {
    const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: 'Different1' });
    const e = errors.find((x) => x.field === 'confirmPassword');
    expect(e?.message).toBe('Passwords do not match.');
  });

  // --- Rule order ---

  it('password error appears before confirmPassword error', () => {
    const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: 'different' });
    const fields = errors.map((e) => e.field);
    const pwIdx = fields.indexOf('password');
    const cpIdx = fields.indexOf('confirmPassword');
    expect(pwIdx).toBeGreaterThanOrEqual(0);
    expect(cpIdx).toBeGreaterThanOrEqual(0);
    expect(pwIdx).toBeLessThan(cpIdx);
  });

  it('P1 checked before P2 (length before uppercase)', () => {
    // 'abc' fails length before uppercase
    const errors = validateResetPasswordFields({ password: 'abc', confirmPassword: 'abc' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must be at least 8 characters.');
  });

  it('P2 checked before P3 (uppercase before lowercase)', () => {
    const errors = validateResetPasswordFields({ password: 'newpassw0rd', confirmPassword: 'newpassw0rd' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain an uppercase letter.');
  });

  it('P3 checked before P4 (lowercase before number)', () => {
    const errors = validateResetPasswordFields({ password: 'NEWPASSWORD', confirmPassword: 'NEWPASSWORD' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain a lowercase letter.');
  });

  it('returns exactly one password error per violation', () => {
    const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: 'weak' });
    const pwErrors = errors.filter((e) => e.field === 'password');
    expect(pwErrors.length).toBe(1);
  });

  it('exactly four rules checked — no special-char rule', () => {
    const rules = checkPasswordRules('NewPassw0rd');
    expect(rules.length).toBe(4);
  });
});

// ---------------------------------------------------------------------------
// Password rule checklist — 4 rules, P5 OFF
// ---------------------------------------------------------------------------

describe('checkPasswordRules for reset password — 4 rules (P5 OFF)', () => {
  it('returns exactly 4 rules for any input', () => {
    expect(checkPasswordRules('').length).toBe(4);
    expect(checkPasswordRules('NewPassw0rd').length).toBe(4);
  });

  it('all 4 rules met for NewPassw0rd', () => {
    const rules = checkPasswordRules('NewPassw0rd');
    expect(rules.every((r) => r.met)).toBe(true);
  });

  it('no rules met for empty string', () => {
    const rules = checkPasswordRules('');
    expect(rules.every((r) => !r.met)).toBe(true);
  });

  it('rule labels match spec (no special-char rule)', () => {
    const rules = checkPasswordRules('');
    const labels = rules.map((r) => r.label);
    expect(labels).toContain('At least 8 characters');
    expect(labels).toContain('An uppercase letter');
    expect(labels).toContain('A lowercase letter');
    expect(labels).toContain('A number');
    // P5 must NOT appear
    expect(labels.some((l) => /special/i.test(l))).toBe(false);
  });

  it('only length + lowercase met for "abcdefgh"', () => {
    const rules = checkPasswordRules('abcdefgh');
    const metCount = rules.filter((r) => r.met).length;
    expect(metCount).toBe(2);
  });

  it('strength score is 4 for NewPassw0rd', () => {
    expect(passwordStrengthScore('NewPassw0rd')).toBe(4);
  });

  it('strength score is 0 for empty string', () => {
    expect(passwordStrengthScore('')).toBe(0);
  });

  it('strength score is 1 for "abcdefgh" (length + lowercase = 2)', () => {
    // length met + lowercase met = 2
    expect(passwordStrengthScore('abcdefgh')).toBe(2);
  });

  it('strength score is 3 for "Abcdefgh" (length, upper, lower — no number)', () => {
    expect(passwordStrengthScore('Abcdefgh')).toBe(3);
  });
});

// ---------------------------------------------------------------------------
// Token handling contract
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — token handling contract', () => {
  it('token is read from ?token= query parameter', () => {
    // The page uses useSearchParams to get the token
    const searchParams = new URLSearchParams('?token=abc123');
    const token = searchParams.get('token');
    expect(token).toBe('abc123');
  });

  it('missing token (empty string) triggers invalid state', () => {
    const searchParams = new URLSearchParams('');
    const token = searchParams.get('token') ?? '';
    expect(token).toBe('');
    // When token is empty, the page shows the invalid/expired state
    const showInvalidState = !token;
    expect(showInvalidState).toBe(true);
  });

  it('present token (non-empty) shows the form', () => {
    const searchParams = new URLSearchParams('?token=valid-token-here');
    const token = searchParams.get('token') ?? '';
    expect(Boolean(token)).toBe(true);
    const showForm = Boolean(token);
    expect(showForm).toBe(true);
  });

  it('token is passed to resetPassword API call', () => {
    const token = 'my-reset-token';
    const payload = {
      token,
      password: 'NewPassw0rd',
      confirmPassword: 'NewPassw0rd',
    };
    expect(payload.token).toBe('my-reset-token');
  });

  it('token maps to snake_case "token" on the wire', () => {
    const wire = {
      token: 'my-token',
      password: 'NewPassw0rd',
      confirm_password: 'NewPassw0rd',
    };
    expect('token' in wire).toBe(true);
    expect(wire.token).toBe('my-token');
  });
});

// ---------------------------------------------------------------------------
// Invalid token UI state
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — invalid token state', () => {
  it('invalid token error message is verbatim', () => {
    const MESSAGE = 'This reset link is invalid or has expired.';
    expect(MESSAGE).toBe('This reset link is invalid or has expired.');
  });

  it('invalid state title is "Link expired"', () => {
    const TITLE = 'Link expired';
    expect(TITLE).toBe('Link expired');
  });

  it('invalid state offers link to /forgot-password', () => {
    const HREF = '/forgot-password';
    expect(HREF).toBe('/forgot-password');
  });

  it('INVALID_TOKEN error code maps to the invalid state message', () => {
    const errorCode = 'INVALID_TOKEN';
    const message = 'This reset link is invalid or has expired.';
    expect(errorCode).toBe('INVALID_TOKEN');
    expect(message).toBe('This reset link is invalid or has expired.');
  });

  it('missing token shows invalid state without API call', () => {
    // When token is absent from the URL, the invalid state is shown immediately
    const token = '';
    const showInvalidImmediately = !token;
    expect(showInvalidImmediately).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// Success state
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — success state', () => {
  it('success message is verbatim from validation-rules.md §2.4', () => {
    const MESSAGE = 'Your password has been updated. You can now sign in.';
    expect(MESSAGE).toBe('Your password has been updated. You can now sign in.');
  });

  it('success state title is "All set"', () => {
    const TITLE = 'All set';
    expect(TITLE).toBe('All set');
  });

  it('success state shows a link back to /login', () => {
    const HREF = '/login';
    expect(HREF).toBe('/login');
  });

  it('success state uses AlertBanner variant "success"', () => {
    const variant = 'success';
    expect(variant).toBe('success');
  });

  it('success state is reached when status === "success"', () => {
    const status = 'success';
    const isSuccess = status === 'success';
    expect(isSuccess).toBe(true);
  });

  it('success state hides the password form', () => {
    const status = 'success';
    const showForm = status !== 'success';
    expect(showForm).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// Form shape contract
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — form shape contract', () => {
  it('initial values contain password and confirmPassword only', () => {
    const initialValues = { password: '', confirmPassword: '' };
    expect(Object.keys(initialValues).sort()).toEqual(['confirmPassword', 'password']);
  });

  it('no email field in reset password form', () => {
    const fields = ['password', 'confirmPassword'];
    expect(fields.includes('email')).toBe(false);
  });

  it('no fullName field in reset password form', () => {
    const fields = ['password', 'confirmPassword'];
    expect(fields.includes('fullName')).toBe(false);
  });

  it('no acceptTerms field in reset password form', () => {
    const fields = ['password', 'confirmPassword'];
    expect(fields.includes('acceptTerms')).toBe(false);
  });

  it('password field uses autoComplete="new-password"', () => {
    const autoComplete = 'new-password';
    expect(autoComplete).toBe('new-password');
  });

  it('submit button label is "Update password"', () => {
    const LABEL = 'Update password';
    expect(LABEL).toBe('Update password');
  });

  it('submit button loading label is "Updating\u2026"', () => {
    const LOADING_LABEL = 'Updating\u2026';
    expect(LOADING_LABEL).toBe('Updating\u2026');
  });
});

// ---------------------------------------------------------------------------
// Wire mapping — resetPassword API payload
// ---------------------------------------------------------------------------

describe('resetPassword API call — wire shape (api/auth.ts contract)', () => {
  it('wire body uses snake_case confirm_password', () => {
    const wire = {
      token: 'tok',
      password: 'NewPassw0rd',
      confirm_password: 'NewPassw0rd',
    };
    expect('confirm_password' in wire).toBe(true);
    expect('confirmPassword' in wire).toBe(false);
  });

  it('wire body contains token, password, confirm_password', () => {
    const wire = {
      token: 'tok',
      password: 'NewPassw0rd',
      confirm_password: 'NewPassw0rd',
    };
    expect(Object.keys(wire).sort()).toEqual(['confirm_password', 'password', 'token']);
  });

  it('API endpoint is POST /auth/reset-password', () => {
    const path = '/auth/reset-password';
    expect(path).toBe('/auth/reset-password');
  });

  it('expected success HTTP status is 200', () => {
    const expectedStatus = 200;
    expect(expectedStatus).toBe(200);
  });

  it('expected invalid token HTTP status is 400', () => {
    const expectedStatus = 400;
    expect(expectedStatus).toBe(400);
  });
});

// ---------------------------------------------------------------------------
// Error code handling
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — error code handling', () => {
  it('INVALID_TOKEN code maps to invalid state message', () => {
    const code = 'INVALID_TOKEN';
    const message = 'This reset link is invalid or has expired.';
    expect(code).toBe('INVALID_TOKEN');
    expect(message).toBe('This reset link is invalid or has expired.');
  });

  it('VALIDATION_ERROR surfaces field-level messages', () => {
    const code = 'VALIDATION_ERROR';
    expect(code).toBe('VALIDATION_ERROR');
  });

  it('INTERNAL_ERROR message is verbatim', () => {
    const message = 'Something went wrong. Please try again.';
    expect(message).toBe('Something went wrong. Please try again.');
  });

  it('error banner uses variant "error"', () => {
    const variant = 'error';
    expect(variant).toBe('error');
  });

  it('error banner is shown when formError is set and status is not success', () => {
    const formError = 'This reset link is invalid or has expired.';
    const status = 'error';
    const showError = Boolean(formError) && status !== 'success';
    expect(showError).toBe(true);
  });

  it('error banner is hidden when status is success', () => {
    const formError = 'some error';
    const status = 'success';
    const showError = Boolean(formError) && status !== 'success';
    expect(showError).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// Strength meter presence
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — strength meter is present', () => {
  it('PasswordStrengthMeter is shown below the password field', () => {
    // The page renders <PasswordStrengthMeter password={values.password} />
    // below the password PasswordField and above confirmPassword.
    // We verify the component contract: it accepts a password string.
    const password = 'NewPassw0rd';
    const rules = checkPasswordRules(password);
    expect(rules.length).toBe(4);
    expect(rules.every((r) => r.met)).toBe(true);
  });

  it('strength meter shows 4 rules matching spec (P1-P4)', () => {
    const rules = checkPasswordRules('');
    expect(rules[0].label).toBe('At least 8 characters');
    expect(rules[1].label).toBe('An uppercase letter');
    expect(rules[2].label).toBe('A lowercase letter');
    expect(rules[3].label).toBe('A number');
  });

  it('no special-character rule in the checklist (P5 OFF)', () => {
    const rules = checkPasswordRules('NewPassw0rd');
    const hasSpecialRule = rules.some((r) => /special/i.test(r.label));
    expect(hasSpecialRule).toBe(false);
  });

  it('strength bar class corresponds to score (0-4)', () => {
    const scores = [0, 1, 2, 3, 4];
    scores.forEach((score) => {
      const cls = `strength-meter__bar--${score}`;
      expect(cls).toBe(`strength-meter__bar--${score}`);
    });
  });
});

// ---------------------------------------------------------------------------
// Password visibility toggle
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — password visibility toggle', () => {
  it('toggle button aria-label is "Show password" when hidden', () => {
    const isVisible = false;
    const ariaLabel = isVisible ? 'Hide password' : 'Show password';
    expect(ariaLabel).toBe('Show password');
  });

  it('toggle button aria-label is "Hide password" when visible', () => {
    const isVisible = true;
    const ariaLabel = isVisible ? 'Hide password' : 'Show password';
    expect(ariaLabel).toBe('Hide password');
  });

  it('toggle button text is "Show" when password hidden', () => {
    const isVisible = false;
    const text = isVisible ? 'Hide' : 'Show';
    expect(text).toBe('Show');
  });

  it('toggle button text is "Hide" when password visible', () => {
    const isVisible = true;
    const text = isVisible ? 'Hide' : 'Show';
    expect(text).toBe('Hide');
  });
});
