import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ArrowLeft, Camera, CheckCircle2 } from 'lucide-react';
import Footer from '../components/Footer';
import Navbar from '../components/Navbar';
import { verifyScannedPickupToken } from '../services/producerService';

export default function ProducerPickupScanPage() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const animationRef = useRef(null);
  const scanningRef = useRef(false);
  const [isScanning, setIsScanning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [manualToken, setManualToken] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const stopCamera = () => {
    scanningRef.current = false;
    if (animationRef.current != null) {
      window.cancelAnimationFrame(animationRef.current);
      animationRef.current = null;
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setIsScanning(false);
  };

  useEffect(() => () => stopCamera(), []);

  const verifyToken = async (token) => {
    if (!token.trim()) {
      setError('No pickup token was found in that QR code.');
      return;
    }
    setSubmitting(true);
    setError('');
    setResult(null);
    try {
      const verification = await verifyScannedPickupToken(token.trim());
      setResult(verification);
      setManualToken('');
    } catch (verificationError) {
      setError(verificationError.message || 'Pickup verification failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const startCamera = async () => {
    setError('');
    setResult(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Camera access is unavailable. Use a secure browser context or enter the token manually.');
      return;
    }
    if (!('BarcodeDetector' in window)) {
      setError('QR scanning is not supported in this browser. Enter the token manually below.');
      return;
    }

    try {
      const detector = new window.BarcodeDetector({ formats: ['qr_code'] });
      streamRef.current = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: 'environment' } },
      });
      if (!videoRef.current) {
        stopCamera();
        return;
      }
      videoRef.current.srcObject = streamRef.current;
      await videoRef.current.play();
      scanningRef.current = true;
      setIsScanning(true);

      const scanFrame = async () => {
        if (!scanningRef.current || !videoRef.current) return;
        try {
          if (videoRef.current.readyState >= 2) {
            const detectedCodes = await detector.detect(videoRef.current);
            const value = detectedCodes[0]?.rawValue;
            if (value) {
              stopCamera();
              await verifyToken(value);
              return;
            }
          }
          animationRef.current = window.requestAnimationFrame(scanFrame);
        } catch {
          stopCamera();
          setError('The QR code could not be read. Try again or enter the token manually.');
        }
      };

      animationRef.current = window.requestAnimationFrame(scanFrame);
    } catch (cameraError) {
      stopCamera();
      setError(
        cameraError.name === 'NotAllowedError'
          ? 'Camera permission was denied. Allow camera access or enter the token manually.'
          : 'Unable to start the camera. Enter the token manually or try another device.'
      );
    }
  };

  const handleManualSubmit = (event) => {
    event.preventDefault();
    stopCamera();
    verifyToken(manualToken);
  };

  return (
    <div className="min-h-screen flex flex-col bg-light-surface">
      <Navbar />
      <main className="flex-1 max-w-4xl w-full mx-auto px-gutter-md py-gutter-xl flex flex-col gap-gutter-lg">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h1 className="font-headline text-headline-lg text-light-on-surface">Pickup QR Scanner</h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Scan a paid consumer ticket to verify and record pickup.
            </p>
          </div>
          <Link
            to="/producer/dashboard?tab=pickup"
            className="inline-flex items-center gap-1 px-gutter-md py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-md"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            Dashboard
          </Link>
        </div>

        {error && (
          <div role="alert" className="flex items-start gap-2 rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm">
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {result && (
          <section role="status" className="rounded-xl p-gutter-lg bg-light-secondary-container/50 text-light-on-secondary-container border border-light-secondary/40 flex flex-col gap-1">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5" aria-hidden="true" />
              <h2 className="font-headline text-title-lg">Pickup verified</h2>
            </div>
            <p className="font-body text-body-sm">
              Reservation #{result.reservation_id} · {result.quantity} {result.quantity_unit} of {result.food_name} · {result.consumer_name}
            </p>
            <p className="font-body text-body-sm">
              Status: {result.reservation_status} · Recorded: {new Date(result.redeemed_at).toLocaleString()}
            </p>
            <p className="font-body text-body-sm">
              {result.estimated_co2e_kg == null
                ? 'CO₂e estimate unavailable: measured food weight or a documented food-type match is missing.'
                : `Estimated CO₂e avoided: ${Number(result.estimated_co2e_kg).toFixed(2)} kg`}
            </p>
          </section>
        )}

        <section className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 flex flex-col gap-gutter-md">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-headline text-title-md text-light-on-surface">Scan QR ticket</h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Camera access is requested only after you start scanning.
              </p>
            </div>
            <button
              type="button"
              onClick={isScanning ? stopCamera : startCamera}
              disabled={submitting}
              className="inline-flex items-center gap-2 px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md disabled:opacity-60"
            >
              <Camera className="w-4 h-4" aria-hidden="true" />
              {isScanning ? 'Stop camera' : 'Start camera'}
            </button>
          </div>
          <video
            ref={videoRef}
            muted
            playsInline
            className={`${isScanning ? 'block' : 'hidden'} w-full max-h-[480px] rounded-lg bg-black object-cover`}
            aria-label="Camera preview for scanning pickup QR tickets"
          />
          {isScanning && (
            <p role="status" className="font-body text-body-sm text-light-on-surface-variant">
              Point the camera at the consumer&apos;s QR ticket.
            </p>
          )}
        </section>

        <form onSubmit={handleManualSubmit} className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 flex flex-col gap-gutter-sm">
          <label htmlFor="manual-pickup-token" className="font-body text-label-md text-light-on-surface">
            Or enter the ticket token manually
          </label>
          <input
            id="manual-pickup-token"
            type="text"
            autoComplete="off"
            value={manualToken}
            onChange={(event) => setManualToken(event.target.value)}
            placeholder="Paste the token displayed with the consumer QR ticket"
            className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
          />
          <button
            type="submit"
            disabled={submitting || !manualToken.trim()}
            className="self-start px-gutter-lg py-2 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md disabled:opacity-60"
          >
            {submitting ? 'Verifying…' : 'Verify token'}
          </button>
        </form>
      </main>
      <Footer />
    </div>
  );
}
