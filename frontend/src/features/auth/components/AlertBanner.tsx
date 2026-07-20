import React from 'react';

type AlertVariant = 'success' | 'error' | 'info';

interface AlertBannerProps {
  variant: AlertVariant;
  message: string;
}

const AlertBanner: React.FC<AlertBannerProps> = ({ variant, message }) => {
  return (
    <div
      className={`alert-banner alert-banner--${variant}`}
      role={variant === 'error' ? 'alert' : 'status'}
      aria-live="polite"
    >
      {message}
    </div>
  );
};

export default AlertBanner;
