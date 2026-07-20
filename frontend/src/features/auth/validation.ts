// Client-side mirror of validation-rules.md
// Rule order and exact messages MUST match the server.

export interface FieldError {
  field: string;
  message: string;
}

// §1 — Password policy (P1–P4; P5 special char is OFF)
export interface PasswordRuleResult {
  label: string;
  met: boolean;
}

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function checkPasswordRules(password: string): PasswordRuleResult[] {
  return [
    {
      label: 'At least 8 characters',
      met: password.length >= 8,
    },
    {
      label: 'An uppercase letter',
      met: /[A-Z]/.test(password),
    },
    {
      label: 'A lowercase letter',
      met: /[a-z]/.test(password),
    },
    {
      label: 'A number',
      met: /[0-9]/.test(password),
    },
  ];
}

export function passwordStrengthScore(password: string): number {
  return checkPasswordRules(password).filter((r) => r.met).length;
}

export function validatePassword(password: string): string | null {
  if (!password || password.length < 8) {
    return 'Password must be at least 8 characters.';
  }
  if (!/[A-Z]/.test(password)) {
    return 'Password must contain an uppercase letter.';
  }
  if (!/[a-z]/.test(password)) {
    return 'Password must contain a lowercase letter.';
  }
  if (!/[0-9]/.test(password)) {
    return 'Password must contain a number.';
  }
  return null;
}

// §2.1 — Register
export function validateRegisterFields(fields: {
  fullName: string;
  email: string;
  password: string;
  confirmPassword: string;
  acceptTerms: boolean;
}): FieldError[] {
  const errors: FieldError[] = [];

  // fullName
  if (!fields.fullName.trim()) {
    errors.push({ field: 'fullName', message: 'Full name is required.' });
  } else if (fields.fullName.trim().length > 120) {
    errors.push({ field: 'fullName', message: 'Full name must be 120 characters or fewer.' });
  }

  // email
  if (!fields.email.trim()) {
    errors.push({ field: 'email', message: 'Email is required.' });
  } else if (!EMAIL_REGEX.test(fields.email.trim())) {
    errors.push({ field: 'email', message: 'Enter a valid email address.' });
  }

  // password
  const pwError = validatePassword(fields.password);
  if (pwError) {
    errors.push({ field: 'password', message: pwError });
  }

  // confirmPassword
  if (!fields.confirmPassword) {
    errors.push({ field: 'confirmPassword', message: 'Please confirm your password.' });
  } else if (fields.confirmPassword !== fields.password) {
    errors.push({ field: 'confirmPassword', message: 'Passwords do not match.' });
  }

  // acceptTerms
  if (!fields.acceptTerms) {
    errors.push({ field: 'acceptTerms', message: 'You must accept the Terms to continue.' });
  }

  return errors;
}

// §2.2 — Login
export function validateLoginFields(fields: {
  email: string;
  password: string;
}): FieldError[] {
  const errors: FieldError[] = [];

  if (!fields.email.trim()) {
    errors.push({ field: 'email', message: 'Email is required.' });
  } else if (!EMAIL_REGEX.test(fields.email.trim())) {
    errors.push({ field: 'email', message: 'Enter a valid email address.' });
  }

  if (!fields.password) {
    errors.push({ field: 'password', message: 'Password is required.' });
  }

  return errors;
}

// §2.3 — Forgot Password
export function validateForgotPasswordFields(fields: {
  email: string;
}): FieldError[] {
  const errors: FieldError[] = [];

  if (!fields.email.trim()) {
    errors.push({ field: 'email', message: 'Email is required.' });
  } else if (!EMAIL_REGEX.test(fields.email.trim())) {
    errors.push({ field: 'email', message: 'Enter a valid email address.' });
  }

  return errors;
}

// §2.4 — Reset Password
export function validateResetPasswordFields(fields: {
  password: string;
  confirmPassword: string;
}): FieldError[] {
  const errors: FieldError[] = [];

  const pwError = validatePassword(fields.password);
  if (pwError) {
    errors.push({ field: 'password', message: pwError });
  }

  if (!fields.confirmPassword) {
    errors.push({ field: 'confirmPassword', message: 'Please confirm your password.' });
  } else if (fields.confirmPassword !== fields.password) {
    errors.push({ field: 'confirmPassword', message: 'Passwords do not match.' });
  }

  return errors;
}
