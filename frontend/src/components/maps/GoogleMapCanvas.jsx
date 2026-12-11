import { useEffect, useRef, useState } from 'react';
import { AlertTriangle, Map as MapIcon, RefreshCw } from 'lucide-react';
import {
  DEFAULT_MAP_CENTER,
  DEFAULT_MAP_OPTIONS,
  DEFAULT_MAP_ZOOM,
} from '../../config/maps';
import { useGoogleMapsLoader } from '../../hooks/useGoogleMapsLoader';

export default function GoogleMapCanvas({
  center = DEFAULT_MAP_CENTER,
  zoom = DEFAULT_MAP_ZOOM,
  heightClass = 'h-72 sm:h-80',
  title = 'Interactive Map',
  subtitle = 'Google Maps JavaScript API',
  ariaLabel = 'Interactive EcoBite Google Map',
  onMapReady,
}) {
  const containerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const { isLoaded, isLoading, error: loaderError, retry } = useGoogleMapsLoader();
  const [initError, setInitError] = useState(null);
  const [mapReady, setMapReady] = useState(false);

  const centerLat = Number(center?.lat ?? DEFAULT_MAP_CENTER.lat);
  const centerLng = Number(center?.lng ?? DEFAULT_MAP_CENTER.lng);

  useEffect(() => {
    if (!isLoaded || !containerRef.current || loaderError) {
      return undefined;
    }

    let cancelled = false;
    setInitError(null);

    async function initMap() {
      try {
        let MapConstructor = window.google?.maps?.Map;
        if (typeof window.google?.maps?.importLibrary === 'function') {
          const mapsLib = await window.google.maps.importLibrary('maps');
          MapConstructor = mapsLib.Map || MapConstructor;
        }

        if (typeof MapConstructor !== 'function') {
          throw new Error('Google Maps Map constructor is not available.');
        }

        if (cancelled || !containerRef.current) return;

        if (!mapInstanceRef.current) {
          const instance = new MapConstructor(containerRef.current, {
            center: { lat: centerLat, lng: centerLng },
            zoom,
            ...DEFAULT_MAP_OPTIONS,
          });
          mapInstanceRef.current = instance;
          setMapReady(true);
          onMapReady?.(instance);
        }
      } catch (err) {
        if (!cancelled) {
          setInitError(err?.message || 'Unable to render the Google Map canvas.');
        }
      }
    }

    initMap();

    return () => {
      cancelled = true;
    };
  }, [centerLat, centerLng, isLoaded, loaderError, onMapReady, zoom]);

  useEffect(() => {
    if (mapInstanceRef.current && isLoaded && !loaderError) {
      mapInstanceRef.current.setCenter({ lat: centerLat, lng: centerLng });
      mapInstanceRef.current.setZoom(zoom);
    }
  }, [centerLat, centerLng, isLoaded, loaderError, zoom]);

  useEffect(() => {
    return () => {
      if (mapInstanceRef.current && window.google?.maps?.event) {
        window.google.maps.event.clearInstanceListeners(mapInstanceRef.current);
      }
      mapInstanceRef.current = null;
    };
  }, []);

  const displayError = loaderError || initError;

  return (
    <section className="bg-light-surface-container-lowest rounded-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] overflow-hidden">
      <div className="px-gutter-lg py-gutter-md border-b border-light-outline-variant/40 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-gutter-sm">
          <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-light-secondary-container text-light-on-secondary-container">
            <MapIcon className="w-4 h-4" aria-hidden="true" />
          </span>
          <div>
            <h2 className="font-headline text-title-md text-light-on-surface">{title}</h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">{subtitle}</p>
          </div>
        </div>

        <span className="px-3 py-1 rounded-full bg-light-surface-container-low border border-light-outline-variant/50 font-mono text-mono-sm text-light-on-surface-variant">
          {displayError ? 'Map Unavailable' : mapReady ? 'Map Active' : 'Loading Map…'}
        </span>
      </div>

      <div className={`relative w-full ${heightClass} bg-light-surface-container-low`}>
        {!displayError && (
          <div
            ref={containerRef}
            role="region"
            aria-label={ariaLabel}
            data-testid="google-map-canvas"
            className="w-full h-full"
          />
        )}

        {(isLoading || (!mapReady && !displayError)) && (
          <div
            aria-busy="true"
            className="absolute inset-0 bg-light-surface-container-low/90 flex flex-col items-center justify-center gap-2 p-gutter-lg text-center"
          >
            <span className="inline-block w-6 h-6 rounded-full border-2 border-light-primary border-t-transparent animate-spin" />
            <p className="font-body text-body-md text-light-on-surface-variant">
              Loading interactive Google Map…
            </p>
          </div>
        )}

        {displayError && (
          <div
            role="alert"
            className="absolute inset-0 bg-light-error-container/30 flex flex-col items-center justify-center gap-gutter-sm p-gutter-xl text-center"
          >
            <AlertTriangle className="w-7 h-7 text-light-error" aria-hidden="true" />
            <p className="font-headline text-title-md text-light-on-surface">
              Google Maps could not be loaded
            </p>
            <p className="font-body text-body-sm text-light-on-surface-variant max-w-md">
              {displayError}
            </p>
            <button
              type="button"
              onClick={() => {
                setInitError(null);
                setMapReady(false);
                retry();
              }}
              className="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container"
            >
              <RefreshCw className="w-4 h-4" aria-hidden="true" />
              <span>Retry Map</span>
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
