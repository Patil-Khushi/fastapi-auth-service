import React from 'react';

interface SubmitButtonProps {
  isSubmitting: boolean;
  label: string;
  loadingLabel?: string;
}

const SubmitButton: React.FC<SubmitButtonProps> = ({
  isSubmitting,
  label,
  loadingLabel,
}) => {
  return (
    <button
      type="submit"
      className="auth-submit-btn"
      disabled={isSubmitting}
      aria-busy={isSubmitting}
    >
      {isSubmitting ? (
        <>
          <span className="spinner" aria-hidden="true" />
          {loadingLabel ?? label}
        </>
      ) : (
        label
      )}
    </button>
  );
};

export default SubmitButton;
