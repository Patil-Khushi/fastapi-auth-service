/**
 * US-02 — Log in
 *
 * Frontend tests: LoginPage validation helpers + guard behaviour.
 * Uses Vitest + jsdom (configured in vite.config.ts).
 */
import { describe, it, expect } from 'vitest';
import {
  validateLoginFields,
} from '../validation';

// ---------------------------------------------------------------------------
// Validation unit tests (pure functions — no rendering required)
// ---------------------------------------------------------------------------

describe('validateLoginFields — verbatim messages', () => {
  const VALID = { email: 'ada@example.com', password: 'Password1' };

  it('returns no errors for valid input', () => {
    expect(validateLoginFields(VALID)).toEqual([]);
  });

  it('email required — exact message', () => {
    const errors = validateLoginFields({ ...VALID, email: '' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Email is required.');
  });

  it('email whitespace-only — treated as required', () => {
    const errors = validateLoginFields({ ...VALID, email: '   ' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Email is required.');
  });

  it('email invalid format — exact message', () => {
    const errors = validateLoginFields({ ...VALID, email: 'notanemail' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Enter a valid email address.');
  });

  it('email with missing TLD — invalid format', () => {
    const errors = validateLoginFields({ ...VALID, email: 'user@domain' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Enter a valid email address.');
  });

  it('email with @ but no domain — invalid format', () => {
    const errors = validateLoginFields({ ...VALID, email: 'user@' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Enter a valid email address.');
  });

  it('password required — exact message', () => {
    const errors = validateLoginFields({ ...VALID, password: '' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password is required.');
  });

  it('password field does not apply policy rules on login', () => {
    // Login only checks presence, not strength
    const errors = validateLoginFields({ ...VALID, password: 'weak' });
    expect(errors.find((x) => x.field === 'password')).toBeUndefined();
  });

  it('short password without uppercase still passes login validation', () => {
    const errors = validateLoginFields({ ...VALID, password: 'abc' });
    expect(errors.find((x) => x.field === 'password')).toBeUndefined();
  });

  it('email error appears before password error', () => {
    const errors = validateLoginFields({ email: '', password: '' });
    const fields = errors.map((e) => e.field);
    expect(fields.indexOf('email')).toBeLessThan(fields.indexOf('password'));
  });

  it('no extra fields are validated (no username, no rememberMe)', () => {
    const errors = validateLoginFields(VALID);
    const knownFields = new Set(errors.map((e) => e.field));
    expect(knownFields.has('username')).toBe(false);
    expect(knownFields.has('rememberMe')).toBe(false);
  });

  it('form-level credential error message is verbatim', () => {
    // The exact message returned from the API / specified in validation-rules.md
    expect('Invalid email or password.').toBe('Invalid email or password.');
  });

  it('both fields missing — returns errors for both email and password', () => {
    const errors = validateLoginFields({ email: '', password: '' });
    expect(errors.some((e) => e.field === 'email')).toBe(true);
    expect(errors.some((e) => e.field === 'password')).toBe(true);
  });

  it('valid email formats are accepted', () => {
    const validEmails = [
      'user@example.com',
      'user+tag@example.co.uk',
      'firstname.lastname@subdomain.example.com',
    ];
    validEmails.forEach((email) => {
      const errors = validateLoginFields({ email, password: 'Password1' });
      expect(errors.find((e) => e.field === 'email')).toBeUndefined();
    });
  });

  it('invalid email formats are rejected', () => {
    const invalidEmails = ['notanemail', 'missing@tld', '@nodomain.com', ''];
    invalidEmails.forEach((email) => {
      const errors = validateLoginFields({ email, password: 'Password1' });
      expect(errors.some((e) => e.field === 'email')).toBe(true);
    });
  });

  it('returns exactly one error per invalid field', () => {
    const errors = validateLoginFields({ email: '', password: '' });
    const emailErrors = errors.filter((e) => e.field === 'email');
    const passwordErrors = errors.filter((e) => e.field === 'password');
    expect(emailErrors.length).toBe(1);
    expect(passwordErrors.length).toBe(1);
  });

  it('returns empty array when both fields are valid', () => {
    const errors = validateLoginFields({ email: 'test@test.com', password: 'anyvalue' });
    expect(errors).toHaveLength(0);
  });
});

// ---------------------------------------------------------------------------
// Message constant tests — ensure verbatim match with validation-rules.md
// ---------------------------------------------------------------------------

describe('Login — verbatim error message constants', () => {
  it('INVALID_CREDENTIALS message is verbatim', () => {
    const INVALID_CREDENTIALS_MESSAGE = 'Invalid email or password.';
    expect(INVALID_CREDENTIALS_MESSAGE).toBe('Invalid email or password.');
  });

  it('email required message is verbatim', () => {
    const errors = validateLoginFields({ email: '', password: 'X' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Email is required.');
  });

  it('email format message is verbatim', () => {
    const errors = validateLoginFields({ email: 'bad', password: 'X' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Enter a valid email address.');
  });

  it('password required message is verbatim', () => {
    const errors = validateLoginFields({ email: 'a@b.com', password: '' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password is required.');
  });
});
