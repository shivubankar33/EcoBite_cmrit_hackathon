import { useCallback, useEffect, useState } from 'react';
import { GOOGLE_MAPS_JS_API_KEY, isGoogleMapsKeyConfigured } from '../config/maps';

const SCRIPT_ELEMENT_ID = 'ecobite-google-maps-js';
const CALLBACK_NAME = '__ecoBiteGoogleMapsReady';
const LOAD_TIMEOUT_MS = 15000;

let sharedPromise = null;
let sharedAuthError = null;
const authListeners = new Set();

function notifyAuthFailure(message) {
  sharedAuthError = message;
  authListeners.forEach((listener) => listener(message));
}

if (typeof window !== 'undefined') {
  const previousAuthFailure = window.gm_authFailure;
  window.gm_authFailure = () => {
    notifyAuthFailure(
      'Google Maps authentication failed. Verify that Maps JavaScript API is enabled, billing is active, and this origin is allowed for VITE_GOOGLE_MAPS_API_KEY.'
    );
    if (typeof previousAuthFailure === 'function') {
      previousAuthFailure();
    }
  };
}

function loadGoogleMapsScript() {
  if (sharedAuthError) {
    return Promise.reject(new Error(sharedAuthError));
  }

  if (typeof window === 'undefined') {
    return Promise.reject(new Error('Google Maps can only load in a browser environment.'));
  }

  if (window.google?.maps?.importLibrary || window.google?.maps?.Map) {
    return Promise.resolve(window.google.maps);
  }

  if (sharedPromise) {
    return sharedPromise;
  }

  if (!isGoogleMapsKeyConfigured()) {
    return Promise.reject(
      new Error(
        'Google Maps API key (VITE_GOOGLE_MAPS_API_KEY) is missing or not configured in frontend/.env.'
      )
    );
  }

  sharedPromise = new Promise((resolve, reject) => {
    const existingAny = document.querySelector('script[src*="maps.googleapis.com/maps/api/js"]');
    if (existingAny) {
      if (window.google?.maps) {
        resolve(window.google.maps);
        return;
      }
      existingAny.addEventListener('load', () => resolve(window.google?.maps), { once: true });
      existingAny.addEventListener(
        'error',
        () => reject(new Error('Unable to load Google Maps JavaScript API script.')),
        { once: true }
      );
      return;
    }

    const existingScript = document.getElementById(SCRIPT_ELEMENT_ID);
    if (existingScript) {
      existingScript.remove();
    }

    const timeoutId = window.setTimeout(() => {
      sharedPromise = null;
      reject(new Error('Timed out while loading Google Maps JavaScript API.'));
    }, LOAD_TIMEOUT_MS);

    window[CALLBACK_NAME] = () => {
      window.clearTimeout(timeoutId);
      if (sharedAuthError) {
        sharedPromise = null;
        reject(new Error(sharedAuthError));
        return;
      }
      if (window.google?.maps) {
        resolve(window.google.maps);
      } else {
        sharedPromise = null;
        reject(new Error('Google Maps loaded, but window.google.maps is unavailable.'));
      }
    };

    const script = document.createElement('script');
    script.id = SCRIPT_ELEMENT_ID;
    script.async = true;
    script.defer = true;
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(
      GOOGLE_MAPS_JS_API_KEY
    )}&v=weekly&loading=async&callback=${CALLBACK_NAME}`;

    script.onerror = () => {
      window.clearTimeout(timeoutId);
      sharedPromise = null;
      reject(
        new Error(
          'Unable to load Google Maps JavaScript API script. Check your network connection or content blockers.'
        )
      );
    };

    document.head.appendChild(script);
  });

  return sharedPromise;
}

export function useGoogleMapsLoader() {
  const [state, setState] = useState(() => {
    if (sharedAuthError) {
      return { status: 'error', error: sharedAuthError };
    }
    if (typeof window !== 'undefined' && (window.google?.maps?.importLibrary || window.google?.maps?.Map)) {
      return { status: 'ready', error: null };
    }
    return { status: 'loading', error: null };
  });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;

    const handleAuthError = (message) => {
      if (active) {
        setState({ status: 'error', error: message });
      }
    };
    authListeners.add(handleAuthError);

    setState((prev) =>
      prev.status === 'ready' ? prev : { status: 'loading', error: null }
    );

    loadGoogleMapsScript()
      .then(() => {
        if (active && !sharedAuthError) {
          setState({ status: 'ready', error: null });
        }
      })
      .catch((err) => {
        if (active) {
          setState({
            status: 'error',
            error: err?.message || 'Failed to initialize Google Maps.',
          });
        }
      });

    return () => {
      active = false;
      authListeners.delete(handleAuthError);
    };
  }, [attempt]);

  const retry = useCallback(() => {
    sharedPromise = null;
    sharedAuthError = null;
    setAttempt((prev) => prev + 1);
  }, []);

  return {
    isLoaded: state.status === 'ready',
    isLoading: state.status === 'loading',
    error: state.error,
    retry,
  };
}
