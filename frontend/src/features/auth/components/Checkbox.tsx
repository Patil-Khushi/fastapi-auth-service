import React from 'react';

interface CheckboxProps {
  id: string;
  checked: boolean;
  disabled?: boolean;
  onChange: (checked: boolean) => void;
  children: React.ReactNode;
}

const Checkbox: React.FC<CheckboxProps> = ({ id, checked, disabled = false, onChange, children }) => {
  return (
    <label className="auth-checkbox" htmlFor={id}>
      <input
        id={id}
        type="checkbox"
        className="auth-checkbox__input"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span className="auth-checkbox__label">{children}</span>
    </label>
  );
};

export default Checkbox;
