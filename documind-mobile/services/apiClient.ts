import axios from 'axios';
import { Platform } from 'react-native';

/**
 * Resolves the backend base URL. Prefers EXPO_PUBLIC_API_URL (see .env.example);
 * falls back to sensible per-platform defaults for local development only.
 */
function resolveBaseUrl(): string {
  if (process.env.EXPO_PUBLIC_API_URL) return process.env.EXPO_PUBLIC_API_URL;
  if (Platform.OS === 'android') return 'http://10.0.2.2:8000/api/v1';
  return 'http://localhost:8000/api/v1';
}

const DEV_AUTH_TOKEN = process.env.EXPO_PUBLIC_DEV_AUTH_TOKEN;

export const API_BASE_URL = resolveBaseUrl();

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    Accept: 'application/json',
  },
});

// The backend runs with ENABLE_DEV_AUTH=true while real Firebase sign-in is
// not built yet (see pdf/security.py verify_user_token). Every request must
// carry this bearer token or the backend returns 401.
apiClient.interceptors.request.use((config) => {
  if (DEV_AUTH_TOKEN) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${DEV_AUTH_TOKEN}`;
  }
  return config;
});

export class ApiError extends Error {
  status?: number;
  constructor(message: string, status?: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error)) {
      const status = error.response?.status;
      const detail =
        (error.response?.data as { detail?: string } | undefined)?.detail ||
        error.message ||
        'Network request failed';
      return Promise.reject(new ApiError(detail, status));
    }
    return Promise.reject(error);
  },
);
