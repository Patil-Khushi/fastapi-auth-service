import React from 'react';

interface BrandingProps {
  tagline?: string;
}

const Branding: React.FC<BrandingProps> = ({ tagline }) => {
  return (
    <div className="branding">
      <div className="branding__logo" aria-hidden="true">
        A
      </div>
      <div className="branding__wordmark">auth-starter</div>
      {tagline && <div className="branding__tagline">{tagline}</div>}
    </div>
  );
};

export default Branding;
