import { useEffect, useState } from 'react';
import QRCode from 'qrcode';

export default function QrCodeSvg({ value, size = 192 }) {
  const [svgMarkup, setSvgMarkup] = useState('');

  useEffect(() => {
    let active = true;
    if (!value) {
      setSvgMarkup('');
      return undefined;
    }

    QRCode.toString(value, {
      type: 'svg',
      width: size,
      margin: 1,
      color: {
        dark: '#012D1D',
        light: '#FFFFFF',
      },
    })
      .then((svg) => {
        if (active) setSvgMarkup(svg);
      })
      .catch(() => {
        if (active) setSvgMarkup('');
      });

    return () => {
      active = false;
    };
  }, [value, size]);

  if (!svgMarkup) {
    return (
      <div
        style={{ width: size, height: size }}
        className="rounded-lg bg-light-surface-container-low flex items-center justify-center font-body text-body-sm text-light-on-surface-variant"
      >
        Generating QR…
      </div>
    );
  }

  return (
    <div
      className="inline-block p-3 bg-white rounded-xl border border-light-outline-variant/50 shadow-sm"
      style={{ width: size + 26, height: size + 26 }}
      dangerouslySetInnerHTML={{ __html: svgMarkup }}
      aria-label="Scannable QR pickup code"
    />
  );
}
