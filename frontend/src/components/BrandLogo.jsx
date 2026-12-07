import React, {useState} from 'react';

/* Logo image with a text fallback, so a missing or blocked file never leaves a broken-image icon. */
export default function BrandLogo({className = '', height}) {
  const [failed, setFailed] = useState(false);
  if (failed) {
    return (
      <span className={'brand-fallback ' + className} style={height ? {fontSize: Math.round(height * 0.5)} : undefined}>
        <span className="brand-fallback-mark" aria-hidden="true">S</span>
        <span>StriveLens</span>
      </span>
    );
  }
  return (
    <img className={className} src="/strivelens-logo.png" alt="StriveLens, career intelligence"
         style={height ? {height} : undefined} onError={() => setFailed(true)} />
  );
}
