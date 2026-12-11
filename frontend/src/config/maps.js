/**
 * Frontend-only Google Maps JavaScript API configuration.
 * Uses ONLY VITE_GOOGLE_MAPS_API_KEY from frontend/.env.
 * Never reference backend/server API keys in frontend code.
 */

export const GOOGLE_MAPS_JS_API_KEY = (
  import.meta.env.VITE_GOOGLE_MAPS_API_KEY || ''
).trim();

export const DEFAULT_MAP_CENTER = {
  lat: 12.9716,
  lng: 77.5946,
};

export const DEFAULT_MAP_ZOOM = 13;

export const DEFAULT_MAP_OPTIONS = {
  mapTypeControl: false,
  streetViewControl: false,
  fullscreenControl: true,
  zoomControl: true,
  clickableIcons: false,
  gestureHandling: 'cooperative',
};

export function isGoogleMapsKeyConfigured() {
  return Boolean(
    GOOGLE_MAPS_JS_API_KEY &&
      !GOOGLE_MAPS_JS_API_KEY.toLowerCase().includes('your-') &&
      !GOOGLE_MAPS_JS_API_KEY.toLowerCase().includes('replace')
  );
}
