import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import {
  ACCESS_TOKEN_STORAGE_KEY,
  USER_STORAGE_KEY,
} from '../services/api';
import {
  fetchCurrentUser,
  loginUser as loginUserApi,
  logoutUser as logoutUserApi,
  registerConsumer as registerConsumerApi,
  registerProducer as registerProducerApi,
  updateUserProfile as updateUserProfileApi,
} from '../services/authService';

const AuthContext = createContext(null);

export function getDashboardPathForRole(role) {
  switch (role) {
    case 'producer':
      return '/producer/dashboard';
    case 'consumer':
      return '/consumer/home';
    case 'admin':
      return '/admin/dashboard';
    default:
      return '/';
  }
}

export function getRoleLabel(role) {
  switch (role) {
    case 'producer':
      return 'Food Producer';
    case 'consumer':
      return 'Consumer';
    case 'admin':
      return 'Platform Admin';
    case 'ngo':
      return 'NGO Partner';
    default:
      return 'Member';
  }
}

function parseTokenExpirationMs(token) {
  if (!token) return null;
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4);
    const payload = JSON.parse(atob(padded));
    return typeof payload.exp === 'number' ? payload.exp * 1000 : null;
  } catch {
    return null;
  }
}

function readStoredUser() {
  try {
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY));
  const [user, setUser] = useState(() => readStoredUser());
  const [isLoading, setIsLoading] = useState(() => Boolean(localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY)));
  const [sessionNotice, setSessionNotice] = useState(null);
  const expiryTimerRef = useRef(null);

  const clearTimer = useCallback(() => {
    if (expiryTimerRef.current) {
      clearTimeout(expiryTimerRef.current);
      expiryTimerRef.current = null;
    }
  }, []);

  const clearAuthState = useCallback(
    (notice = null) => {
      clearTimer();
      localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
      localStorage.removeItem(USER_STORAGE_KEY);
      setToken(null);
      setUser(null);
      if (notice) {
        setSessionNotice(notice);
      }
    },
    [clearTimer]
  );

  const scheduleTokenExpiry = useCallback(
    (activeToken) => {
      clearTimer();
      const expMs = parseTokenExpirationMs(activeToken);
      if (!expMs) return;

      const remainingMs = expMs - Date.now();
      if (remainingMs <= 0) {
        clearAuthState('Your session has expired. Please sign in again.');
        return;
      }

      // Cap setTimeout to 24 days to avoid 32-bit timer overflow
      const safeDelay = Math.min(remainingMs, 2_000_000_000);
      expiryTimerRef.current = setTimeout(() => {
        clearAuthState('Your session has expired. Please sign in again.');
      }, safeDelay);
    },
    [clearAuthState, clearTimer]
  );

  const persistSession = useCallback(
    (authData) => {
      localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, authData.access_token);
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(authData.user));
      setToken(authData.access_token);
      setUser(authData.user);
      setSessionNotice(null);
      scheduleTokenExpiry(authData.access_token);
      return authData.user;
    },
    [scheduleTokenExpiry]
  );

  // Validate persisted token on initial mount
  useEffect(() => {
    let active = true;
    const storedToken = localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);

    if (!storedToken) {
      setIsLoading(false);
      return undefined;
    }

    const expMs = parseTokenExpirationMs(storedToken);
    if (expMs !== null && expMs <= Date.now()) {
      clearAuthState('Your session has expired. Please sign in again.');
      setIsLoading(false);
      return undefined;
    }

    scheduleTokenExpiry(storedToken);

    fetchCurrentUser()
      .then((freshUser) => {
        if (!active) return;
        localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(freshUser));
        setUser(freshUser);
      })
      .catch((err) => {
        if (!active) return;
        if (err?.status === 401) {
          clearAuthState(err.message || 'Your session has expired. Please sign in again.');
        }
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
      clearTimer();
    };
  }, [clearAuthState, clearTimer, scheduleTokenExpiry]);

  // Listen for 401 token expiry/revocation broadcasts from Axios
  useEffect(() => {
    const handleExpired = (event) => {
      const msg = event?.detail?.message || 'Your session has expired. Please sign in again.';
      clearAuthState(msg);
    };

    window.addEventListener('ecobite:auth-expired', handleExpired);
    return () => {
      window.removeEventListener('ecobite:auth-expired', handleExpired);
    };
  }, [clearAuthState]);

  const login = useCallback(
    async (credentials) => {
      const data = await loginUserApi(credentials);
      return persistSession(data);
    },
    [persistSession]
  );

  const registerConsumer = useCallback(
    async (payload) => {
      const data = await registerConsumerApi(payload);
      return persistSession(data);
    },
    [persistSession]
  );

  const registerProducer = useCallback(
    async (payload) => {
      const data = await registerProducerApi(payload);
      return persistSession(data);
    },
    [persistSession]
  );

  const logout = useCallback(async () => {
    try {
      if (localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY)) {
        await logoutUserApi();
      }
    } catch {
      // Token may already be expired or revoked; always clear client session.
    } finally {
      clearAuthState(null);
    }
  }, [clearAuthState]);

  const refreshProfile = useCallback(async () => {
    const freshUser = await fetchCurrentUser();
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(freshUser));
    setUser(freshUser);
    return freshUser;
  }, []);

  const updateProfile = useCallback(async (payload) => {
    const updatedUser = await updateUserProfileApi(payload);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(updatedUser));
    setUser(updatedUser);
    return updatedUser;
  }, []);

  const clearSessionNotice = useCallback(() => {
    setSessionNotice(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        isLoading,
        sessionNotice,
        clearSessionNotice,
        login,
        registerConsumer,
        registerProducer,
        logout,
        refreshProfile,
        updateProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider.');
  }
  return ctx;
}
