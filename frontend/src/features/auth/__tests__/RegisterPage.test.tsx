/**
 * US-01 — Register an account
 *
 * Frontend component tests: RegisterPage + validation helpers.
 * Uses Vitest + jsdom (configured in vite.config.ts).
 */
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';

// ---- Validation helpers (pure, no DOM needed) ----
import {
  validateRegisterFields,
  validatePassword,
  checkPasswordRules,
  passwordStrengthScore,
} from '../validation';

// ---------------------------------------------------------------------------
// Validation unit tests (pure functions — no rendering required)
// ---------------------------------------------------------------------------

describe('validatePassword — verbatim messages', () => {
  it('P1 — returns exact message when fewer than 8 chars', () => {
    expect(validatePassword('Sh0rt')).toBe('Password must be at least 8 characters.');
  });

  it('P2 — returns exact message when no uppercase', () => {
    expect(validatePassword('password1')).toBe('Password must contain an uppercase letter.');
  });

  it('P3 — returns exact message when no lowercase', () => {
    expect(validatePassword('PASSWORD1')).toBe('Password must contain a lowercase letter.');
  });

  it('P4 — returns exact message when no number', () => {
    expect(validatePassword('Passworddd')).toBe('Password must contain a number.');
  });

  it('P5 is OFF — no special character required, returns null', () => {
    expect(validatePassword('Password1')).toBeNull();
  });

  it('P5 is OFF — special characters are allowed', () => {
    expect(validatePassword('P@ssword1!')).toBeNull();
  });

  it('Rule order: length checked before uppercase', () => {
    expect(validatePassword('abc')).toBe('Password must be at least 8 characters.');
  });

  it('Rule order: uppercase checked before lowercase', () => {
    expect(validatePassword('password1')).toBe('Password must contain an uppercase letter.');
  });

  it('Rule order: lowercase checked before number', () => {
    expect(validatePassword('PASSWORD1')).toBe('Password must contain a lowercase letter.');
  });

  it('Rule order: number is the last rule', () => {
    expect(validatePassword('Passworddd')).toBe('Password must contain a number.');
  });
});

describe('checkPasswordRules — exactly 4 rules (P5 OFF)', () => {
  it('returns exactly 4 rules', () => {
    expect(checkPasswordRules('').length).toBe(4);
  });

  it('all rules unmet for empty string', () => {
    const rules = checkPasswordRules('');
    expect(rules.every((r) => !r.met)).toBe(true);
  });

  it('all rules met for Password1', () => {
    const rules = checkPasswordRules('Password1');
    expect(rules.every((r) => r.met)).toBe(true);
  });

  it('length + lowercase met for "abcdefgh"', () => {
    const rules = checkPasswordRules('abcdefgh');
    const met = rules.filter((r) => r.met);
    expect(met.length).toBe(2);
  });
});

describe('passwordStrengthScore', () => {
  it('returns 0 for empty string', () => {
    expect(passwordStrengthScore('')).toBe(0);
  });

  it('returns 4 for Password1', () => {
    expect(passwordStrengthScore('Password1')).toBe(4);
  });

  it('returns 2 for "abcdefgh"', () => {
    expect(passwordStrengthScore('abcdefgh')).toBe(2);
  });
});

describe('validateRegisterFields — verbatim messages', () => {
  const VALID = {
    fullName: 'Ada Lovelace',
    email: 'ada@example.com',
    password: 'Password1',
    confirmPassword: 'Password1',
    acceptTerms: true,
  };

  it('returns no errors for valid input', () => {
    expect(validateRegisterFields(VALID)).toEqual([]);
  });

  it('fullName required — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, fullName: '' });
    const e = errors.find((x) => x.field === 'fullName');
    expect(e?.message).toBe('Full name is required.');
  });

  it('fullName whitespace-only — treated as required', () => {
    const errors = validateRegisterFields({ ...VALID, fullName: '   ' });
    const e = errors.find((x) => x.field === 'fullName');
    expect(e?.message).toBe('Full name is required.');
  });

  it('fullName > 120 chars — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, fullName: 'A'.repeat(121) });
    const e = errors.find((x) => x.field === 'fullName');
    expect(e?.message).toBe('Full name must be 120 characters or fewer.');
  });

  it('fullName exactly 120 chars — no error', () => {
    const errors = validateRegisterFields({ ...VALID, fullName: 'A'.repeat(120) });
    expect(errors.find((x) => x.field === 'fullName')).toBeUndefined();
  });

  it('email required — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, email: '' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Email is required.');
  });

  it('email invalid format — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, email: 'notanemail' });
    const e = errors.find((x) => x.field === 'email');
    expect(e?.message).toBe('Enter a valid email address.');
  });

  it('password P1 — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, password: 'Sh0rt', confirmPassword: 'Sh0rt' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must be at least 8 characters.');
  });

  it('password P2 — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, password: 'password1', confirmPassword: 'password1' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain an uppercase letter.');
  });

  it('password P3 — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, password: 'PASSWORD1', confirmPassword: 'PASSWORD1' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain a lowercase letter.');
  });

  it('password P4 — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, password: 'Passworddd', confirmPassword: 'Passworddd' });
    const e = errors.find((x) => x.field === 'password');
    expect(e?.message).toBe('Password must contain a number.');
  });

  it('P5 OFF — no special char needed', () => {
    const errors = validateRegisterFields({ ...VALID, password: 'Password1', confirmPassword: 'Password1' });
    expect(errors.find((x) => x.field === 'password')).toBeUndefined();
  });

  it('confirmPassword empty — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, confirmPassword: '' });
    const e = errors.find((x) => x.field === 'confirmPassword');
    expect(e?.message).toBe('Please confirm your password.');
  });

  it('confirmPassword mismatch — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, confirmPassword: 'Different1' });
    const e = errors.find((x) => x.field === 'confirmPassword');
    expect(e?.message).toBe('Passwords do not match.');
  });

  it('acceptTerms false — exact message', () => {
    const errors = validateRegisterFields({ ...VALID, acceptTerms: false });
    const e = errors.find((x) => x.field === 'acceptTerms');
    expect(e?.message).toBe('You must accept the Terms to continue.');
  });

  it('fullName error appears before email error', () => {
    const errors = validateRegisterFields({ ...VALID, fullName: '', email: '' });
    const fields = errors.map((e) => e.field);
    expect(fields.indexOf('fullName')).toBeLessThan(fields.indexOf('email'));
  });

  it('no username or phone fields are present in error output', () => {
    const errors = validateRegisterFields(VALID);
    const knownFields = new Set(errors.map((e) => e.field));
    expect(knownFields.has('username')).toBe(false);
    expect(knownFields.has('phone')).toBe(false);
  });
});
