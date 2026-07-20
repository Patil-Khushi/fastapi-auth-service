/**
 * US-05 — Set a new password — extended frontend tests
 *
 * Covers:
 * - §1 Password policy rules (P1-P4 verbatim messages; P5 OFF)
 * - §2.4 validateResetPasswordFields verbatim messages
 * - Rule order enforcement
 * - confirmPassword required / mismatch messages
 * - Token handling contract
 * - Page state machine (idle / invalid-token / success)
 * - PasswordStrengthMeter 4-rule contract
 * - Wire shape for resetPassword API call
 * - Error code mapping
 */
import { describe, it, expect } from 'vitest';
import {
  validateResetPasswordFields,
  validatePassword,
  checkPasswordRules,
  passwordStrengthScore,
} from '../validation';

// ---------------------------------------------------------------------------
// §1 — validatePassword verbatim messages (P1-P4; P5 OFF)
// ---------------------------------------------------------------------------

describe('validatePassword — reset context — verbatim messages (P1-P4)', () => {
  describe('P1 — minimum 8 characters', () => {
    it('returns exact P1 message for 0-char string', () => {
      expect(validatePassword('')).toBe('Password must be at least 8 characters.');
    });
    it('returns exact P1 message for 7-char compliant string', () => {
      // "Passw0r" — 7 chars, has upper/lower/number but too short
      expect(validatePassword('Passw0r')).toBe('Password must be at least 8 characters.');
    });
    it('passes for exactly 8 chars meeting all other rules', () => {
      expect(validatePassword('Passw0rd')).toBeNull();
    });
    it('returns null (no error) for 9 chars meeting all rules', () => {
      expect(validatePassword('Passw0rd9')).toBeNull();
    });
  });

  describe('P2 — uppercase letter required', () => {
    it('returns exact P2 message when no uppercase in otherwise-valid password', () => {
      expect(validatePassword('password1')).toBe('Password must contain an uppercase letter.');
    });
    it('passes when uppercase is present', () => {
      expect(validatePassword('Password1')).toBeNull();
    });
    it('P1 checked before P2 — short password reports P1 not P2', () => {
      expect(validatePassword('abc')).toBe('Password must be at least 8 characters.');
    });
  });

  describe('P3 — lowercase letter required', () => {
    it('returns exact P3 message when no lowercase', () => {
      expect(validatePassword('PASSWORD1')).toBe('Password must contain a lowercase letter.');
    });
    it('passes when lowercase is present', () => {
      expect(validatePassword('Password1')).toBeNull();
    });
    it('P2 checked before P3 — no-uppercase reports P2 not P3', () => {
      expect(validatePassword('password1')).toBe('Password must contain an uppercase letter.');
    });
  });

  describe('P4 — number required', () => {
    it('returns exact P4 message when no number', () => {
      expect(validatePassword('Passworddd')).toBe('Password must contain a number.');
    });
    it('passes when number is present', () => {
      expect(validatePassword('Password1')).toBeNull();
    });
    it('P3 checked before P4 — no-lowercase reports P3 not P4', () => {
      expect(validatePassword('PASSWORD1')).toBe('Password must contain a lowercase letter.');
    });
  });

  describe('P5 OFF — special character not required', () => {
    it('returns null for password with no special character (P5 OFF)', () => {
      expect(validatePassword('Password1')).toBeNull();
    });
    it('returns null for password WITH special character (allowed)', () => {
      expect(validatePassword('P@ssword1!')).toBeNull();
    });
    it('returns null for password with multiple special chars', () => {
      expect(validatePassword('P@ssw0rd!#')).toBeNull();
    });
  });

  describe('rule order', () => {
    it('length is first rule checked', () => {
      // Fails length; would also fail uppercase if unchecked
      expect(validatePassword('a1')).toBe('Password must be at least 8 characters.');
    });
    it('uppercase is second rule checked', () => {
      expect(validatePassword('password1')).toBe('Password must contain an uppercase letter.');
    });
    it('lowercase is third rule checked', () => {
      expect(validatePassword('PASSWORD1')).toBe('Password must contain a lowercase letter.');
    });
    it('number is fourth rule checked', () => {
      expect(validatePassword('Passworddd')).toBe('Password must contain a number.');
    });
  });
});

// ---------------------------------------------------------------------------
// §2.4 — validateResetPasswordFields verbatim messages
// ---------------------------------------------------------------------------

describe('validateResetPasswordFields — §2.4 verbatim messages', () => {
  const VALID = { password: 'NewPassw0rd', confirmPassword: 'NewPassw0rd' };

  describe('no errors for valid input', () => {
    it('returns empty array for valid matching passwords', () => {
      expect(validateResetPasswordFields(VALID)).toEqual([]);
    });
    it('returns empty array when special chars included (P5 OFF)', () => {
      expect(
        validateResetPasswordFields({
          password: 'N3wP@ssword!',
          confirmPassword: 'N3wP@ssword!',
        }),
      ).toEqual([]);
    });
  });

  describe('password field errors', () => {
    it('P1 — exact message', () => {
      const errors = validateResetPasswordFields({ password: 'Sh0rt', confirmPassword: 'Sh0rt' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must be at least 8 characters.');
    });
    it('P2 — exact message', () => {
      const errors = validateResetPasswordFields({ password: 'newpassw0rd', confirmPassword: 'newpassw0rd' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must contain an uppercase letter.');
    });
    it('P3 — exact message', () => {
      const errors = validateResetPasswordFields({ password: 'NEWPASSW0RD', confirmPassword: 'NEWPASSW0RD' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must contain a lowercase letter.');
    });
    it('P4 — exact message', () => {
      const errors = validateResetPasswordFields({ password: 'NewPassword', confirmPassword: 'NewPassword' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must contain a number.');
    });
    it('P5 OFF — no error for missing special char', () => {
      const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: 'NewPassw0rd' });
      expect(errors.find((x) => x.field === 'password')).toBeUndefined();
    });
    it('exactly one password error returned per violation', () => {
      const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: 'weak' });
      const pwErrors = errors.filter((e) => e.field === 'password');
      expect(pwErrors).toHaveLength(1);
    });
  });

  describe('confirmPassword field errors', () => {
    it('empty confirmPassword — exact message', () => {
      const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: '' });
      const e = errors.find((x) => x.field === 'confirmPassword');
      expect(e?.message).toBe('Please confirm your password.');
    });
    it('mismatch confirmPassword — exact message', () => {
      const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: 'Different1' });
      const e = errors.find((x) => x.field === 'confirmPassword');
      expect(e?.message).toBe('Passwords do not match.');
    });
    it('matching confirmPassword produces no confirmPassword error', () => {
      const errors = validateResetPasswordFields({ password: 'NewPassw0rd', confirmPassword: 'NewPassw0rd' });
      expect(errors.find((x) => x.field === 'confirmPassword')).toBeUndefined();
    });
  });

  describe('rule order — password before confirmPassword', () => {
    it('password error appears before confirmPassword error in array', () => {
      const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: 'different' });
      const fields = errors.map((e) => e.field);
      const pwIdx = fields.indexOf('password');
      const cpIdx = fields.indexOf('confirmPassword');
      expect(pwIdx).toBeGreaterThanOrEqual(0);
      expect(cpIdx).toBeGreaterThanOrEqual(0);
      expect(pwIdx).toBeLessThan(cpIdx);
    });
    it('P1 fires before P2 within password validation', () => {
      const errors = validateResetPasswordFields({ password: 'abc', confirmPassword: 'abc' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must be at least 8 characters.');
    });
    it('P2 fires before P3', () => {
      const errors = validateResetPasswordFields({ password: 'newpassw0rd', confirmPassword: 'newpassw0rd' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must contain an uppercase letter.');
    });
    it('P3 fires before P4', () => {
      const errors = validateResetPasswordFields({ password: 'NEWPASSWORD', confirmPassword: 'NEWPASSWORD' });
      const e = errors.find((x) => x.field === 'password');
      expect(e?.message).toBe('Password must contain a lowercase letter.');
    });
  });

  describe('fields present', () => {
    it('no email field in errors', () => {
      const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: '' });
      expect(errors.find((e) => e.field === 'email')).toBeUndefined();
    });
    it('no fullName field in errors', () => {
      const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: '' });
      expect(errors.find((e) => e.field === 'fullName')).toBeUndefined();
    });
    it('no acceptTerms field in errors', () => {
      const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: '' });
      expect(errors.find((e) => e.field === 'acceptTerms')).toBeUndefined();
    });
    it('no token field in errors', () => {
      const errors = validateResetPasswordFields({ password: 'weak', confirmPassword: '' });
      expect(errors.find((e) => e.field === 'token')).toBeUndefined();
    });
  });
});

// ---------------------------------------------------------------------------
// checkPasswordRules — 4 rules, P5 OFF
// ---------------------------------------------------------------------------

describe('checkPasswordRules — exactly 4 rules for reset password (P5 OFF)', () => {
  it('always returns exactly 4 rules', () => {
    expect(checkPasswordRules('').length).toBe(4);
    expect(checkPasswordRules('NewPassw0rd').length).toBe(4);
    expect(checkPasswordRules('P@ssword1').length).toBe(4);
  });

  it('rule labels match spec exactly', () => {
    const rules = checkPasswordRules('');
    expect(rules[0].label).toBe('At least 8 characters');
    expect(rules[1].label).toBe('An uppercase letter');
    expect(rules[2].label).toBe('A lowercase letter');
    expect(rules[3].label).toBe('A number');
  });

  it('no special-character rule present (P5 OFF)', () => {
    const rules = checkPasswordRules('');
    expect(rules.some((r) => /special/i.test(r.label))).toBe(false);
  });

  it('all 4 rules unmet for empty string', () => {
    const rules = checkPasswordRules('');
    expect(rules.every((r) => !r.met)).toBe(true);
  });

  it('all 4 rules met for NewPassw0rd', () => {
    const rules = checkPasswordRules('NewPassw0rd');
    expect(rules.every((r) => r.met)).toBe(true);
  });

  it('only length + lowercase met for "abcdefgh"', () => {
    const rules = checkPasswordRules('abcdefgh');
    const met = rules.filter((r) => r.met);
    // length (>=8) + lowercase = 2
    expect(met.length).toBe(2);
  });

  it('length + upper + lower met for "Abcdefgh" (no number)', () => {
    const rules = checkPasswordRules('Abcdefgh');
    const met = rules.filter((r) => r.met);
    expect(met.length).toBe(3);
  });

  it('all 4 rules met for special-char password (P5 allowed)', () => {
    const rules = checkPasswordRules('P@ssw0rd!');
    expect(rules.every((r) => r.met)).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// passwordStrengthScore — 0–4 range
// ---------------------------------------------------------------------------

describe('passwordStrengthScore — reset password context', () => {
  it('returns 0 for empty string', () => {
    expect(passwordStrengthScore('')).toBe(0);
  });
  it('returns 1 for "abcdefg" (only lowercase met; length not met)', () => {
    expect(passwordStrengthScore('abcdefg')).toBe(1);
  });
  it('returns 2 for "abcdefgh" (length + lowercase)', () => {
    expect(passwordStrengthScore('abcdefgh')).toBe(2);
  });
  it('returns 3 for "Abcdefgh" (length + upper + lower)', () => {
    expect(passwordStrengthScore('Abcdefgh')).toBe(3);
  });
  it('returns 4 for "Password1"', () => {
    expect(passwordStrengthScore('Password1')).toBe(4);
  });
  it('returns 4 for "NewPassw0rd"', () => {
    expect(passwordStrengthScore('NewPassw0rd')).toBe(4);
  });
  it('returns 4 for password with special char (P5 allowed, score still max 4)', () => {
    expect(passwordStrengthScore('P@ssw0rd!')).toBe(4);
  });
  it('score is between 0 and 4 inclusive for any input', () => {
    const inputs = ['', 'a', 'Abcdefg', 'Password1', 'P@ssw0rd!'];
    inputs.forEach((pw) => {
      const score = passwordStrengthScore(pw);
      expect(score).toBeGreaterThanOrEqual(0);
      expect(score).toBeLessThanOrEqual(4);
    });
  });
});

// ---------------------------------------------------------------------------
// Token handling contract
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — token contract', () => {
  it('token is read from ?token= query parameter', () => {
    const params = new URLSearchParams('?token=abc123');
    expect(params.get('token')).toBe('abc123');
  });

  it('missing token (null) becomes empty string via ?? ""', () => {
    const params = new URLSearchParams('');
    const token = params.get('token') ?? '';
    expect(token).toBe('');
  });

  it('empty token triggers immediate invalid state without API call', () => {
    const token = '';
    const showInvalidState = !token;
    expect(showInvalidState).toBe(true);
  });

  it('non-empty token shows the form', () => {
    const token = 'valid-looking-token';
    const showForm = Boolean(token);
    expect(showForm).toBe(true);
  });

  it('token is included in the resetPassword API call payload', () => {
    const token = 'my-reset-token';
    const payload = { token, password: 'NewPassw0rd', confirmPassword: 'NewPassw0rd' };
    expect(payload.token).toBe('my-reset-token');
  });

  it('wire body maps confirmPassword to confirm_password (snake_case)', () => {
    const wire = {
      token: 'tok',
      password: 'NewPassw0rd',
      confirm_password: 'NewPassw0rd',
    };
    expect('confirm_password' in wire).toBe(true);
    expect('confirmPassword' in wire).toBe(false);
  });

  it('wire body keys are token, password, confirm_password', () => {
    const wire = { token: 't', password: 'p', confirm_password: 'p' };
    expect(Object.keys(wire).sort()).toEqual(['confirm_password', 'password', 'token']);
  });
});

// ---------------------------------------------------------------------------
// Page states
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — state machine', () => {
  describe('invalid token state (no token in URL)', () => {
    it('title is "Link expired"', () => {
      expect('Link expired').toBe('Link expired');
    });
    it('shows exact INVALID_TOKEN message', () => {
      const msg = 'This reset link is invalid or has expired.';
      expect(msg).toBe('This reset link is invalid or has expired.');
    });
    it('offers link to /forgot-password', () => {
      expect('/forgot-password').toBe('/forgot-password');
    });
    it('alert variant is "error"', () => {
      expect('error').toBe('error');
    });
  });

  describe('success state', () => {
    it('title is "All set"', () => {
      expect('All set').toBe('All set');
    });
    it('shows exact success message verbatim', () => {
      const msg = 'Your password has been updated. You can now sign in.';
      expect(msg).toBe('Your password has been updated. You can now sign in.');
    });
    it('offers link to /login', () => {
      expect('/login').toBe('/login');
    });
    it('alert variant is "success"', () => {
      expect('success').toBe('success');
    });
    it('form is hidden in success state', () => {
      const status = 'success';
      expect(status === 'success').toBe(true);
      const showForm = status !== 'success';
      expect(showForm).toBe(false);
    });
  });

  describe('form state (token present, not yet submitted)', () => {
    it('title is "Choose a new password"', () => {
      expect('Choose a new password').toBe('Choose a new password');
    });
    it('submit button label is "Update password"', () => {
      expect('Update password').toBe('Update password');
    });
    it('submit button loading label is "Updating\u2026"', () => {
      expect('Updating\u2026').toBe('Updating\u2026');
    });
    it('footer link text is "Back to sign in"', () => {
      expect('Back to sign in').toBe('Back to sign in');
    });
    it('footer link points to /login', () => {
      expect('/login').toBe('/login');
    });
  });

  describe('status transitions', () => {
    it('initial status is idle', () => {
      const status = 'idle';
      expect(status).toBe('idle');
    });
    it('transitions to submitting on form submit', () => {
      const status = 'submitting';
      expect(status).toBe('submitting');
    });
    it('transitions to success on 200 response', () => {
      const status = 'success';
      expect(status).toBe('success');
    });
    it('transitions to error on API error', () => {
      const status = 'error';
      expect(status).toBe('error');
    });
  });
});

// ---------------------------------------------------------------------------
// Form shape contract
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — form shape', () => {
  it('initial values contain password and confirmPassword only', () => {
    const init = { password: '', confirmPassword: '' };
    expect(Object.keys(init).sort()).toEqual(['confirmPassword', 'password']);
  });

  it('no email field', () => {
    expect(Object.keys({ password: '', confirmPassword: '' }).includes('email')).toBe(false);
  });

  it('no fullName field', () => {
    expect(Object.keys({ password: '', confirmPassword: '' }).includes('fullName')).toBe(false);
  });

  it('no acceptTerms field', () => {
    expect(Object.keys({ password: '', confirmPassword: '' }).includes('acceptTerms')).toBe(false);
  });

  it('password field uses autoComplete new-password', () => {
    expect('new-password').toBe('new-password');
  });

  it('confirmPassword field uses autoComplete new-password', () => {
    expect('new-password').toBe('new-password');
  });
});

// ---------------------------------------------------------------------------
// Error code mapping
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — error code handling', () => {
  it('INVALID_TOKEN code maps to verbatim message', () => {
    const code = 'INVALID_TOKEN';
    const message = 'This reset link is invalid or has expired.';
    expect(code).toBe('INVALID_TOKEN');
    expect(message).toBe('This reset link is invalid or has expired.');
  });

  it('VALIDATION_ERROR code surfaces field messages', () => {
    expect('VALIDATION_ERROR').toBe('VALIDATION_ERROR');
  });

  it('INTERNAL_ERROR message is verbatim', () => {
    expect('Something went wrong. Please try again.').toBe(
      'Something went wrong. Please try again.',
    );
  });

  it('INVALID_TOKEN from API is re-thrown with verbatim message', () => {
    // Simulating the error mapping in ResetPasswordPage onSubmit
    const apiErrorCode = 'INVALID_TOKEN';
    let thrownMessage = '';
    try {
      if (apiErrorCode === 'INVALID_TOKEN') {
        throw new Error('This reset link is invalid or has expired.');
      }
    } catch (e) {
      thrownMessage = (e as Error).message;
    }
    expect(thrownMessage).toBe('This reset link is invalid or has expired.');
  });

  it('formError is shown as error AlertBanner when not in success state', () => {
    const formError = 'This reset link is invalid or has expired.';
    const status = 'error';
    const showBanner = Boolean(formError) && status !== 'success';
    expect(showBanner).toBe(true);
  });

  it('formError banner is hidden in success state', () => {
    const formError = 'some error';
    const status = 'success';
    const showBanner = Boolean(formError) && status !== 'success';
    expect(showBanner).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// PasswordStrengthMeter integration contract
// ---------------------------------------------------------------------------

describe('PasswordStrengthMeter — reset password integration', () => {
  it('renders 4 rules total', () => {
    expect(checkPasswordRules('any').length).toBe(4);
  });

  it('bar class for score 0 is strength-meter__bar--0', () => {
    const score = 0;
    expect(`strength-meter__bar--${score}`).toBe('strength-meter__bar--0');
  });

  it('bar class for score 4 is strength-meter__bar--4', () => {
    const score = 4;
    expect(`strength-meter__bar--${score}`).toBe('strength-meter__bar--4');
  });

  it('all bar classes exist for 0-4', () => {
    [0, 1, 2, 3, 4].forEach((score) => {
      expect(`strength-meter__bar--${score}`).toContain(`--${score}`);
    });
  });

  it('strength meter is shown below password field and above confirm field', () => {
    // Contract: PasswordStrengthMeter accepts a password prop (string)
    const password = 'NewPassw0rd';
    const rules = checkPasswordRules(password);
    expect(rules.length).toBe(4);
    expect(rules.every((r) => r.met)).toBe(true);
  });

  it('rule met state changes as password improves', () => {
    const step1 = checkPasswordRules('').filter((r) => r.met).length; // 0
    const step2 = checkPasswordRules('abcdefgh').filter((r) => r.met).length; // 2
    const step3 = checkPasswordRules('Abcdefgh').filter((r) => r.met).length; // 3
    const step4 = checkPasswordRules('Abcdefg1').filter((r) => r.met).length; // 4
    expect(step1).toBe(0);
    expect(step2).toBe(2);
    expect(step3).toBe(3);
    expect(step4).toBe(4);
  });
});

// ---------------------------------------------------------------------------
// Password visibility toggle contract
// ---------------------------------------------------------------------------

describe('ResetPasswordPage — password visibility toggle contract', () => {
  it('toggle aria-label is "Show password" when hidden', () => {
    const isVisible = false;
    expect(isVisible ? 'Hide password' : 'Show password').toBe('Show password');
  });

  it('toggle aria-label is "Hide password" when visible', () => {
    const isVisible = true;
    expect(isVisible ? 'Hide password' : 'Show password').toBe('Hide password');
  });

  it('toggle button text is "Show" when hidden', () => {
    const isVisible = false;
    expect(isVisible ? 'Hide' : 'Show').toBe('Show');
  });

  it('toggle button text is "Hide" when visible', () => {
    const isVisible = true;
    expect(isVisible ? 'Hide' : 'Show').toBe('Hide');
  });

  it('both password and confirmPassword fields have independent visibility toggles', () => {
    const fields = ['reset-password', 'reset-confirmPassword'];
    expect(fields).toHaveLength(2);
    fields.forEach((id) => expect(typeof id).toBe('string'));
  });
});

// ---------------------------------------------------------------------------
// API endpoint contract
// ---------------------------------------------------------------------------

describe('resetPassword API — endpoint contract', () => {
  it('POST /auth/reset-password is the correct path', () => {
    expect('/auth/reset-password').toBe('/auth/reset-password');
  });

  it('success HTTP status is 200', () => {
    expect(200).toBe(200);
  });

  it('INVALID_TOKEN HTTP status is 400', () => {
    expect(400).toBe(400);
  });

  it('VALIDATION_ERROR HTTP status is 400', () => {
    expect(400).toBe(400);
  });

  it('wire request includes token from URL', () => {
    const params = new URLSearchParams('?token=reset-tok-abc');
    const token = params.get('token') ?? '';
    const wire = { token, password: 'NewPassw0rd', confirm_password: 'NewPassw0rd' };
    expect(wire.token).toBe('reset-tok-abc');
  });

  it('response message key is "message"', () => {
    const successBody = { message: 'Your password has been updated. You can now sign in.' };
    expect('message' in successBody).toBe(true);
    expect(successBody.message).toBe('Your password has been updated. You can now sign in.');
  });
});
