import type { ApiError, ApiErrorResponse } from './types';

export class ApiClientError extends Error {
  public readonly code: string;
  public readonly details?: { field: string; message: string }[];
  public readonly status: number;

  constructor(
    code: string,
    message: string,
    status: number,
    details?: { field: string; message: string }[],
  ) {
    super(message);
    this.code = code;
    this.details = details;
    this.status = status;
    this.name = 'ApiClientError';
  }
}

const BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1';

let accessToken: string | null = null;
let refreshPromise: Promise<string> | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

async function doRefresh(): Promise<string> {
  const response = await fetch(`${BASE_URL}/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  });
  if (!response.ok) {
    throw new ApiClientError(
      'INVALID_TOKEN',
      'Your session has expired. Please sign in again.',
      response.status,
    );
  }
  const data = (await response.json()) as { access_token: string; token_type: string };
  const newToken = data.access_token;
  setAccessToken(newToken);
  return newToken;
}

async function refreshToken(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = doRefresh().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  retry = true,
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };

  if (accessToken) {
    headers['Authorization'] = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    credentials: 'include',
    headers,
  });

  if (response.status === 401 && retry) {
    try {
      const newToken = await refreshToken();
      headers['Authorization'] = `Bearer ${newToken}`;
      const retried = await fetch(`${BASE_URL}${path}`, {
        ...options,
        credentials: 'include',
        headers,
      });
      return handleResponse<T>(retried);
    } catch {
      setAccessToken(null);
      throw new ApiClientError(
        'INVALID_TOKEN',
        'Your session has expired. Please sign in again.',
        401,
      );
    }
  }

  return handleResponse<T>(response);
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    if (response.status === 204) {
      return undefined as unknown as T;
    }
    return response.json() as Promise<T>;
  }

  let errorBody: ApiErrorResponse | null = null;
  try {
    errorBody = (await response.json()) as ApiErrorResponse;
  } catch {
    // non-JSON error
  }

  const apiError: ApiError = errorBody?.error ?? {
    code: 'INTERNAL_ERROR',
    message: 'Something went wrong. Please try again.',
  };

  throw new ApiClientError(
    apiError.code,
    apiError.message,
    response.status,
    apiError.details,
  );
}

export const apiClient = {
  get: <T>(path: string) => request<T>(path, { method: 'GET' }),
  post: <T>(path: string, body: unknown) =>
    request<T>(path, { method: 'POST', body: JSON.stringify(body) }),
  delete: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
};
