import axios from 'axios';

export const ACCESS_TOKEN_STORAGE_KEY = 'ecobite_access_token';
export const USER_STORAGE_KEY = 'ecobite_user';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

function extractFastApiErrors(detail) {
  if (typeof detail === 'string') {
    return { message: detail, fieldErrors: {} };
  }

  if (Array.isArray(detail)) {
    const fieldErrors = {};
    const messages = [];

    for (const item of detail) {
      if (!item || typeof item !== 'object') continue;
      const rawMsg = typeof item.msg === 'string' ? item.msg.replace(/^Value error,\s*/i, '') : 'Invalid value.';
      const loc = Array.isArray(item.loc) ? item.loc : [];
      const fieldName = loc.length > 0 ? String(loc[loc.length - 1]) : null;
      if (fieldName && fieldName !== 'body' && !fieldErrors[fieldName]) {
        fieldErrors[fieldName] = rawMsg;
      }
      messages.push(rawMsg);
    }

    return {
      message: messages[0] || 'Please check the highlighted fields and try again.',
      fieldErrors,
    };
  }

  return { message: null, fieldErrors: {} };
}

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status ?? null;
    const rawDetail = error.response?.data?.detail;
    const { message: detailMessage, fieldErrors } = extractFastApiErrors(rawDetail);

    const message =
      detailMessage ||
      error.message ||
      'An unexpected network error occurred.';

    const requestUrl = error.config?.url || '';
    const isAuthCredentialAttempt =
      requestUrl.includes('/auth/login') || requestUrl.includes('/auth/register');

    if (status === 401 && !isAuthCredentialAttempt && localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY)) {
      window.dispatchEvent(
        new CustomEvent('ecobite:auth-expired', {
          detail: { message },
        })
      );
    }

    return Promise.reject({
      status,
      message,
      fieldErrors,
      data: error.response?.data ?? null,
    });
  }
);

export default api;
