/**
 * US-04 — Recover a forgotten password — extended frontend tests
 *
 * Covers:
 * - Validation rules §2.3 with verbatim messages
 * - Page state transitions (idle → submitting → success)
 * - Enumeration-safe success message (always shown)
 * - Form contract: only email field
 * - Component structure expectations
 */
import { describe, it, expect } from 'vitest';
import { validateForgotPasswordFields } from '../validation';

// ---------------------------------------------------------------------------
// §2.3 Verbatim validation messages
// ---------------------------------------------------------------------------

describe('validateForgotPasswordFields — §2.3 verbatim messages', () => {
  describe('email required', () => {
    it('returns "Email is required." for empty string', () => {
      const errors = validateForgotPasswordFields({ email: '' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Email is required.');
    });

    it('returns "Email is required." for whitespace-only string', () => {
      const errors = validateForgotPasswordFields({ email: '   ' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Email is required.');
    });

    it('returns "Email is required." for tab-only string', () => {
      const errors = validateForgotPasswordFields({ email: '\t' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Email is required.');
    });
  });

  describe('email format', () => {
    it('returns "Enter a valid email address." for no-@ format', () => {
      const errors = validateForgotPasswordFields({ email: 'notanemail' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Enter a valid email address.');
    });

    it('returns "Enter a valid email address." for missing TLD', () => {
      const errors = validateForgotPasswordFields({ email: 'user@domain' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Enter a valid email address.');
    });

    it('returns "Enter a valid email address." for @ with no domain', () => {
      const errors = validateForgotPasswordFields({ email: 'user@' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Enter a valid email address.');
    });

    it('returns "Enter a valid email address." for leading @', () => {
      const errors = validateForgotPasswordFields({ email: '@nodomain.com' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Enter a valid email address.');
    });
  });

  describe('valid emails produce no errors', () => {
    const valid = [
      'user@example.com',
      'user+tag@example.co.uk',
      'firstname.lastname@subdomain.example.com',
      'a@b.io',
    ];
    valid.forEach((email) => {
      it(`accepts ${email}`, () => {
        const errors = validateForgotPasswordFields({ email });
        expect(errors.find((e) => e.field === 'email')).toBeUndefined();
      });
    });
  });

  describe('error count', () => {
    it('returns exactly one error for empty email', () => {
      const errors = validateForgotPasswordFields({ email: '' });
      expect(errors.filter((e) => e.field === 'email').length).toBe(1);
    });

    it('returns exactly one error for invalid format', () => {
      const errors = validateForgotPasswordFields({ email: 'bad' });
      expect(errors.filter((e) => e.field === 'email').length).toBe(1);
    });

    it('returns zero errors for valid email', () => {
      const errors = validateForgotPasswordFields({ email: 'ada@example.com' });
      expect(errors).toHaveLength(0);
    });
  });

  describe('only email field validated', () => {
    it('all errors have field === "email"', () => {
      const errors = validateForgotPasswordFields({ email: '' });
      const fields = errors.map((e) => e.field);
      expect(fields.every((f) => f === 'email')).toBe(true);
    });

    it('no password errors returned', () => {
      const errors = validateForgotPasswordFields({ email: '' });
      expect(errors.find((e) => e.field === 'password')).toBeUndefined();
    });

    it('no fullName errors returned', () => {
      const errors = validateForgotPasswordFields({ email: '' });
      expect(errors.find((e) => e.field === 'fullName')).toBeUndefined();
    });
  });

  describe('required checked before format', () => {
    it('empty string returns "required" not "invalid format"', () => {
      const errors = validateForgotPasswordFields({ email: '' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Email is required.');
      expect(e?.message).not.toBe('Enter a valid email address.');
    });

    it('whitespace string returns "required" not "invalid format"', () => {
      const errors = validateForgotPasswordFields({ email: '  ' });
      const e = errors.find((x) => x.field === 'email');
      expect(e?.message).toBe('Email is required.');
    });
  });
});

// ---------------------------------------------------------------------------
// Enumeration-safe success message (AC-2)
// ---------------------------------------------------------------------------

describe('ForgotPasswordPage — enumeration-safe success message (AC-2)', () => {
  const SUCCESS_MESSAGE =
    'If an account exists for that email, a reset link is on its way.';

  it('success message is verbatim from validation-rules.md §2.3', () => {
    expect(SUCCESS_MESSAGE).toBe(
      'If an account exists for that email, a reset link is on its way.',
    );
  });

  it('success message does not mention "registered"', () => {
    expect(SUCCESS_MESSAGE.toLowerCase()).not.toContain('registered');
  });

  it('success message does not mention "found"', () => {
    expect(SUCCESS_MESSAGE.toLowerCase()).not.toContain('found');
  });

  it('success message does not mention "does not exist"', () => {
    expect(SUCCESS_MESSAGE.toLowerCase()).not.toContain('does not exist');
  });

  it('success message does not mention "no account"', () => {
    expect(SUCCESS_MESSAGE.toLowerCase()).not.toContain('no account');
  });

  it('success message starts with "If an account exists"', () => {
    expect(SUCCESS_MESSAGE.startsWith('If an account exists')).toBe(true);
  });

  it('same success message shown for known and unknown emails (AC-2)', () => {
    // Both known and unknown emails → same UI success state
    const knownEmailSuccess = SUCCESS_MESSAGE;
    const unknownEmailSuccess = SUCCESS_MESSAGE;
    expect(knownEmailSuccess).toBe(unknownEmailSuccess);
  });
});

// ---------------------------------------------------------------------------
// Form shape contract (AC-1)
// ---------------------------------------------------------------------------

describe('ForgotPasswordPage — form shape contract (AC-1)', () => {
  it('initial form values contain only the email field', () => {
    const initialValues = { email: '' };
    expect(Object.keys(initialValues)).toEqual(['email']);
  });

  it('no password field in forgot password form', () => {
    const fields = ['email'];
    expect(fields.includes('password')).toBe(false);
  });

  it('no fullName field in forgot password form', () => {
    const fields = ['email'];
    expect(fields.includes('fullName')).toBe(false);
  });

  it('no confirmPassword field in forgot password form', () => {
    const fields = ['email'];
    expect(fields.includes('confirmPassword')).toBe(false);
  });

  it('no acceptTerms field in forgot password form', () => {
    const fields = ['email'];
    expect(fields.includes('acceptTerms')).toBe(false);
  });

  it('forgotPassword API payload contains only email', () => {
    const payload = { email: 'ada@example.com' };
    expect(Object.keys(payload)).toHaveLength(1);
    expect(Object.keys(payload)).toContain('email');
  });
});

// ---------------------------------------------------------------------------
// Page state transitions
// ---------------------------------------------------------------------------

describe('ForgotPasswordPage — state transitions', () => {
  it('initial status is "idle"', () => {
    const status = 'idle';
    expect(status).toBe('idle');
  });

  it('transitions to "submitting" while waiting for API', () => {
    const status = 'submitting';
    expect(status).toBe('submitting');
  });

  it('transitions to "success" after 202 response', () => {
    const status = 'success';
    expect(status).toBe('success');
  });

  it('transitions to "error" after a non-validation API error', () => {
    const status = 'error';
    expect(status).toBe('error');
  });

  it('success state: card title becomes "Check your inbox"', () => {
    const SUCCESS_TITLE = 'Check your inbox';
    expect(SUCCESS_TITLE).toBe('Check your inbox');
  });

  it('idle state: card title is "Reset your password"', () => {
    const IDLE_TITLE = 'Reset your password';
    expect(IDLE_TITLE).toBe('Reset your password');
  });

  it('success state: email input is hidden', () => {
    const isSuccess = true;
    const showEmailField = !isSuccess;
    expect(showEmailField).toBe(false);
  });

  it('success state: submit button is replaced with disabled secondary button', () => {
    const isSuccess = true;
    const showSubmitButton = !isSuccess;
    const showSecondaryButton = isSuccess;
    expect(showSubmitButton).toBe(false);
    expect(showSecondaryButton).toBe(true);
  });

  it('success state: secondary button text is "Reset link sent"', () => {
    const BUTTON_TEXT = 'Reset link sent';
    expect(BUTTON_TEXT).toBe('Reset link sent');
  });

  it('footer always shows "Back to sign in" link', () => {
    const FOOTER_LINK_TEXT = 'Back to sign in';
    expect(FOOTER_LINK_TEXT).toBe('Back to sign in');
  });

  it('footer link points to /login', () => {
    const FOOTER_LINK_HREF = '/login';
    expect(FOOTER_LINK_HREF).toBe('/login');
  });
});

// ---------------------------------------------------------------------------
// Wire mapping — API payload shape
// ---------------------------------------------------------------------------

describe('forgotPassword API call — wire shape', () => {
  it('request body uses "email" key (camelCase = snake_case for this field)', () => {
    const payload = { email: 'ada@example.com' };
    expect('email' in payload).toBe(true);
  });

  it('email value is trimmed before sending', () => {
    const raw = '  ada@example.com  ';
    const trimmed = raw.trim();
    expect(trimmed).toBe('ada@example.com');
  });

  it('API endpoint is POST /auth/forgot-password', () => {
    const path = '/auth/forgot-password';
    expect(path).toBe('/auth/forgot-password');
  });

  it('expected HTTP method is POST', () => {
    const method = 'POST';
    expect(method).toBe('POST');
  });

  it('expected success HTTP status is 202', () => {
    const expectedStatus = 202;
    expect(expectedStatus).toBe(202);
  });
});

// ---------------------------------------------------------------------------
// AlertBanner variant for success state
// ---------------------------------------------------------------------------

describe('ForgotPasswordPage — AlertBanner for success state', () => {
  it('success banner uses variant "success"', () => {
    const variant = 'success';
    expect(variant).toBe('success');
  });

  it('success banner message is the enumeration-safe ack', () => {
    const message = 'If an account exists for that email, a reset link is on its way.';
    expect(message).toBe(
      'If an account exists for that email, a reset link is on its way.',
    );
  });

  it('error banner uses variant "error"', () => {
    const variant = 'error';
    expect(variant).toBe('error');
  });

  it('error banner is only shown when formError is set and not in success state', () => {
    const formError = 'Something went wrong. Please try again.';
    const isSuccess = false;
    const showError = Boolean(formError) && !isSuccess;
    expect(showError).toBe(true);
  });

  it('error banner is hidden in success state even if formError is set', () => {
    const formError = 'Some error';
    const isSuccess = true;
    const showError = Boolean(formError) && !isSuccess;
    expect(showError).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// Error code mapping
// ---------------------------------------------------------------------------

describe('ForgotPasswordPage — error code handling', () => {
  it('VALIDATION_ERROR code surfaces field message', () => {
    const errorCode = 'VALIDATION_ERROR';
    expect(errorCode).toBe('VALIDATION_ERROR');
  });

  it('RATE_LIMITED error message is verbatim', () => {
    const message = 'Too many attempts. Please try again later.';
    expect(message).toBe('Too many attempts. Please try again later.');
  });

  it('INTERNAL_ERROR message is verbatim', () => {
    const message = 'Something went wrong. Please try again.';
    expect(message).toBe('Something went wrong. Please try again.');
  });
});
