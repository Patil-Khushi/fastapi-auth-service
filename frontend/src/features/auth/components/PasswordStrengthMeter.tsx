import React from 'react';
import { checkPasswordRules, passwordStrengthScore } from '../validation';

interface PasswordStrengthMeterProps {
  password: string;
}

const PasswordStrengthMeter: React.FC<PasswordStrengthMeterProps> = ({ password }) => {
  const rules = checkPasswordRules(password);
  const score = passwordStrengthScore(password);

  return (
    <div className="strength-meter" aria-label="Password strength">
      <div className="strength-meter__track" role="presentation">
        <div
          className={`strength-meter__bar strength-meter__bar--${score}`}
          role="progressbar"
          aria-valuenow={score}
          aria-valuemin={0}
          aria-valuemax={4}
          aria-label={`Password strength: ${score} of 4 rules met`}
        />
      </div>
      <ul className="strength-meter__rules" aria-label="Password requirements">
        {rules.map((rule) => (
          <li
            key={rule.label}
            className={`strength-meter__rule${rule.met ? ' strength-meter__rule--met' : ''}`}
          >
            <span className="strength-meter__rule-icon" aria-hidden="true">
              {rule.met ? '✓' : '✗'}
            </span>
            <span>{rule.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
};

export default PasswordStrengthMeter;
