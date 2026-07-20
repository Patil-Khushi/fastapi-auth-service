import React, { useState } from 'react';

interface PasswordFieldProps {
  id: string;
  label: string;
  value: string;
  placeholder?: string;
  hasError?: boolean;
  errorMessage?: string;
  disabled?: boolean;
  autoComplete?: string;
  noMargin?: boolean;
  onChange: (value: string) => void;
  onBlur?: () => void;
}

const PasswordField: React.FC<PasswordFieldProps> = ({
  id,
  label,
  value,
  placeholder,
  hasError = false,
  errorMessage,
  disabled = false,
  autoComplete,
  noMargin = false,
  onChange,
  onBlur,
}) => {
  const [isVisible, setIsVisible] = useState(false);
  const errorId = `${id}-error`;

  return (
    <div className={noMargin ? 'auth-field auth-field--no-margin' : 'auth-field'}>
      <label className="auth-field__label" htmlFor={id}>
        {label}
      </label>
      <div className="auth-field__control">
        <input
          id={id}
          type={isVisible ? 'text' : 'password'}
          value={value}
          placeholder={placeholder}
          disabled={disabled}
          autoComplete={autoComplete}
          className={`auth-field__input auth-field__input--with-toggle${
            hasError ? ' auth-field__input--error' : ''
          }`}
          aria-describedby={hasError && errorMessage ? errorId : undefined}
          aria-invalid={hasError ? true : undefined}
          onChange={(e) => onChange(e.target.value)}
          onBlur={onBlur}
        />
        <button
          type="button"
          className="auth-field__toggle"
          aria-label={isVisible ? 'Hide password' : 'Show password'}
          onClick={() => setIsVisible((v) => !v)}
          tabIndex={0}
        >
          {isVisible ? 'Hide' : 'Show'}
        </button>
      </div>
      {hasError && errorMessage && (
        <p className="auth-field__error" id={errorId} role="alert">
          {errorMessage}
        </p>
      )}
    </div>
  );
};

export default PasswordField;
