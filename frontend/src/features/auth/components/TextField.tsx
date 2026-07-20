import React from 'react';

interface TextFieldProps {
  id: string;
  label: string;
  type?: 'text' | 'email';
  value: string;
  placeholder?: string;
  hasError?: boolean;
  errorMessage?: string;
  hint?: string;
  disabled?: boolean;
  autoComplete?: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
}

const TextField: React.FC<TextFieldProps> = ({
  id,
  label,
  type = 'text',
  value,
  placeholder,
  hasError = false,
  errorMessage,
  hint,
  disabled = false,
  autoComplete,
  onChange,
  onBlur,
}) => {
  const errorId = `${id}-error`;
  const hintId = `${id}-hint`;

  const describedBy = [
    hasError && errorMessage ? errorId : null,
    hint ? hintId : null,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className="auth-field">
      <label className="auth-field__label" htmlFor={id}>
        {label}
      </label>
      <div className="auth-field__control">
        <input
          id={id}
          type={type}
          value={value}
          placeholder={placeholder}
          disabled={disabled}
          autoComplete={autoComplete}
          className={`auth-field__input${hasError ? ' auth-field__input--error' : ''}`}
          aria-describedby={describedBy || undefined}
          aria-invalid={hasError ? true : undefined}
          onChange={(e) => onChange(e.target.value)}
          onBlur={onBlur}
        />
      </div>
      {hasError && errorMessage && (
        <p className="auth-field__error" id={errorId} role="alert">
          {errorMessage}
        </p>
      )}
      {hint && !hasError && (
        <p className="auth-field__hint" id={hintId}>
          {hint}
        </p>
      )}
    </div>
  );
};

export default TextField;
