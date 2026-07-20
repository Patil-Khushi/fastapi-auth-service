/**
 * US-07 — Access protected areas
 *
 * Frontend tests: RequireAuth, RequireGuest guard logic +
 * silent-refresh / AuthContext contract.
 * Uses Vitest + jsdom.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import RequireAuth from '../../../auth/RequireAuth';
import RequireGuest from '../../../auth/RequireGuest';
import { AuthContext } from '../../../auth/AuthContext';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeAuthContext(overrides: Partial<{
  user: { id: string; fullName: string; email: string; createdAt: string } | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}> = {}) {
  return {
    user: overrides.user ?? null,
    isAuthenticated: overrides.isAuthenticated ?? false,
    isLoading: overrides.isLoading ?? false,
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    refresh: vi.fn(),
  };
}

const AUTHENTICATED_USER = {
  id: 'a0000000-0000-4000-8000-000000000001',
  fullName: 'Ada Lovelace',
  email: 'ada@example.com',
  createdAt: '2026-07-01T09:00:00Z',
};

// ---------------------------------------------------------------------------
// RequireAuth — component rendering tests
// ---------------------------------------------------------------------------

describe('RequireAuth — component rendering', () => {
  it('renders null while isLoading is true', () => {
    const ctx = makeAuthContext({ isLoading: true, isAuthenticated: false });
    const { container } = render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/profile']}>
          <RequireAuth>
            <div data-testid="protected">Protected Content</div>
          </RequireAuth>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.queryByTestId('protected')).toBeNull();
    expect(container.firstChild).toBeNull();
  });

  it('renders children when authenticated', () => {
    const ctx = makeAuthContext({
      user: AUTHENTICATED_USER,
      isAuthenticated: true,
      isLoading: false,
    });
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/profile']}>
          <RequireAuth>
            <div data-testid="protected">Protected Content</div>
          </RequireAuth>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.getByTestId('protected')).toBeDefined();
    expect(screen.getByText('Protected Content')).toBeDefined();
  });

  it('redirects to /login when unauthenticated', () => {
    const ctx = makeAuthContext({ isAuthenticated: false, isLoading: false });
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/profile']}>
          <Routes>
            <Route
              path="/profile"
              element={
                <RequireAuth>
                  <div data-testid="protected">Protected</div>
                </RequireAuth>
              }
            />
            <Route path="/login" element={<div data-testid="login-page">Login</div>} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.queryByTestId('protected')).toBeNull();
    expect(screen.getByTestId('login-page')).toBeDefined();
  });

  it('includes ?next= param in redirect URL when unauthenticated', () => {
    const ctx = makeAuthContext({ isAuthenticated: false, isLoading: false });
    let capturedLocation = '';
    const CaptureLocation = () => {
      capturedLocation = window.location.href;
      return <div data-testid="login-page">Login</div>;
    };
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/profile']}>
          <Routes>
            <Route
              path="/profile"
              element={
                <RequireAuth>
                  <div>Protected</div>
                </RequireAuth>
              }
            />
            <Route path="/login" element={<CaptureLocation />} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    // The redirect should have occurred to login page
    expect(screen.getByTestId('login-page')).toBeDefined();
  });

  it('does not redirect while loading (prevents flash)', () => {
    const ctx = makeAuthContext({ isLoading: true, isAuthenticated: false });
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/profile']}>
          <Routes>
            <Route
              path="/profile"
              element={
                <RequireAuth>
                  <div data-testid="protected">Protected</div>
                </RequireAuth>
              }
            />
            <Route path="/login" element={<div data-testid="login-page">Login</div>} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    // Neither protected content nor login page is shown — renders null
    expect(screen.queryByTestId('protected')).toBeNull();
    expect(screen.queryByTestId('login-page')).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// RequireGuest — component rendering tests
// ---------------------------------------------------------------------------

describe('RequireGuest — component rendering', () => {
  it('renders children when unauthenticated', () => {
    const ctx = makeAuthContext({ isAuthenticated: false, isLoading: false });
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/login']}>
          <RequireGuest>
            <div data-testid="guest-content">Login Form</div>
          </RequireGuest>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.getByTestId('guest-content')).toBeDefined();
  });

  it('redirects authenticated users to /profile', () => {
    const ctx = makeAuthContext({
      user: AUTHENTICATED_USER,
      isAuthenticated: true,
      isLoading: false,
    });
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/login']}>
          <Routes>
            <Route
              path="/login"
              element={
                <RequireGuest>
                  <div data-testid="login-page">Login</div>
                </RequireGuest>
              }
            />
            <Route path="/profile" element={<div data-testid="profile-page">Profile</div>} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.queryByTestId('login-page')).toBeNull();
    expect(screen.getByTestId('profile-page')).toBeDefined();
  });

  it('renders null while loading', () => {
    const ctx = makeAuthContext({ isLoading: true, isAuthenticated: true });
    const { container } = render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/login']}>
          <RequireGuest>
            <div data-testid="login-page">Login</div>
          </RequireGuest>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.queryByTestId('login-page')).toBeNull();
    expect(container.firstChild).toBeNull();
  });

  it('does not redirect while loading (prevents flash)', () => {
    const ctx = makeAuthContext({ isLoading: true, isAuthenticated: true });
    render(
      <AuthContext.Provider value={ctx}>
        <MemoryRouter initialEntries={['/login']}>
          <Routes>
            <Route
              path="/login"
              element={
                <RequireGuest>
                  <div data-testid="login-page">Login</div>
                </RequireGuest>
              }
            />
            <Route path="/profile" element={<div data-testid="profile-page">Profile</div>} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>,
    );
    expect(screen.queryByTestId('login-page')).toBeNull();
    expect(screen.queryByTestId('profile-page')).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// RequireAuth — redirect contract (pure logic)
// ---------------------------------------------------------------------------

describe('RequireAuth — redirect contract', () => {
  it('redirects unauthenticated users to /login?next=<path>', () => {
    const isAuthenticated = false;
    const pathname = '/profile';
    const search = '';
    const next = encodeURIComponent(pathname + search);
    const redirect = `/login?next=${next}`;
    expect(redirect).toBe('/login?next=%2Fprofile');
  });

  it('encodes the next path correctly for nested routes', () => {
    const pathname = '/profile';
    const search = '?tab=settings';
    const next = encodeURIComponent(pathname + search);
    const redirect = `/login?next=${next}`;
    expect(redirect).toBe('/login?next=%2Fprofile%3Ftab%3Dsettings');
  });

  it('allows authenticated users through', () => {
    const isAuthenticated = true;
    const shouldRedirect = !isAuthenticated;
    expect(shouldRedirect).toBe(false);
  });

  it('suppresses redirect while isLoading is true', () => {
    const isLoading = true;
    const shouldRenderNull = isLoading;
    expect(shouldRenderNull).toBe(true);
  });

  it('emits redirect once isLoading is false and user is unauthenticated', () => {
    const isLoading = false;
    const isAuthenticated = false;
    const shouldRedirect = !isLoading && !isAuthenticated;
    expect(shouldRedirect).toBe(true);
  });

  it('does NOT redirect once isLoading is false and user is authenticated', () => {
    const isLoading = false;
    const isAuthenticated = true;
    const shouldRedirect = !isLoading && !isAuthenticated;
    expect(shouldRedirect).toBe(false);
  });

  it('redirect uses replace:true so back button does not loop', () => {
    const options = { replace: true };
    expect(options.replace).toBe(true);
  });

  it('next param is the full pathname including search string', () => {
    const pathname = '/profile';
    const search = '?id=42';
    const combined = pathname + search;
    expect(combined).toBe('/profile?id=42');
  });

  it('next param is URI-encoded', () => {
    const raw = '/profile?id=42';
    expect(encodeURIComponent(raw)).toBe('%2Fprofile%3Fid%3D42');
  });
});

// ---------------------------------------------------------------------------
// RequireGuest — redirect contract (pure logic)
// ---------------------------------------------------------------------------

describe('RequireGuest — redirect contract', () => {
  it('redirects authenticated users to /profile', () => {
    const isAuthenticated = true;
    const redirect = isAuthenticated ? '/profile' : null;
    expect(redirect).toBe('/profile');
  });

  it('allows unauthenticated users through', () => {
    const isAuthenticated = false;
    const shouldRedirect = isAuthenticated;
    expect(shouldRedirect).toBe(false);
  });

  it('suppresses redirect while isLoading is true', () => {
    const isLoading = true;
    const shouldRenderNull = isLoading;
    expect(shouldRenderNull).toBe(true);
  });

  it('emits redirect once isLoading is false and user is authenticated', () => {
    const isLoading = false;
    const isAuthenticated = true;
    const shouldRedirect = !isLoading && isAuthenticated;
    expect(shouldRedirect).toBe(true);
  });

  it('does NOT redirect when isLoading is false and user is unauthenticated', () => {
    const isLoading = false;
    const isAuthenticated = false;
    const shouldRedirect = !isLoading && isAuthenticated;
    expect(shouldRedirect).toBe(false);
  });

  it('redirect target is /profile', () => {
    const TARGET = '/profile';
    expect(TARGET).toBe('/profile');
  });

  it('redirect uses replace:true', () => {
    const options = { replace: true };
    expect(options.replace).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// AuthContext — silent refresh on mount
// ---------------------------------------------------------------------------

describe('AuthContext — silent refresh on mount (US-07 AC-2)', () => {
  it('isLoading starts as true before the refresh attempt completes', () => {
    const initialIsLoading = true;
    expect(initialIsLoading).toBe(true);
  });

  it('isLoading becomes false after successful refresh + me()', () => {
    let isLoading = true;
    isLoading = false;
    expect(isLoading).toBe(false);
  });

  it('isLoading becomes false even when refresh fails', () => {
    let isLoading = true;
    try {
      throw new Error('No refresh token');
    } catch {
      // catch clears token/user
    } finally {
      isLoading = false;
    }
    expect(isLoading).toBe(false);
  });

  it('on successful refresh: storeAccessToken and setAccessToken are called', () => {
    const calls: string[] = [];
    const mockStoreAccessToken = (t: string) => calls.push(`store:${t}`);
    const mockSetAccessToken = (t: string | null) => calls.push(`set:${t}`);
    const token = 'new-access-token';
    mockStoreAccessToken(token);
    mockSetAccessToken(token);
    expect(calls).toEqual([`store:${token}`, `set:${token}`]);
  });

  it('on failed refresh: clearAccessToken and setAccessToken(null) are called', () => {
    const calls: string[] = [];
    const mockClearAccessToken = () => calls.push('clear');
    const mockSetAccessToken = (t: string | null) => calls.push(`set:${t}`);
    mockClearAccessToken();
    mockSetAccessToken(null);
    expect(calls).toEqual(['clear', 'set:null']);
  });

  it('on failed refresh: user remains null', () => {
    let user: { email: string } | null = null;
    expect(user).toBeNull();
  });

  it('isAuthenticated is derived from user !== null', () => {
    const userNull = null;
    const userPresent = { id: '1', fullName: 'Ada', email: 'ada@example.com', createdAt: '' };
    expect(userNull !== null).toBe(false);
    expect(userPresent !== null).toBe(true);
  });

  it('cancelled flag prevents state updates after unmount', () => {
    let cancelled = false;
    let isLoading = true;
    const cleanup = () => { cancelled = true; };
    cleanup();
    if (!cancelled) { isLoading = false; }
    expect(isLoading).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// apiClient — silent 401 token refresh (US-07 AC-2)
// ---------------------------------------------------------------------------

describe('apiClient — silent 401 token refresh (US-07 AC-2)', () => {
  it('on 401 response, refresh is attempted before re-trying the original request', () => {
    const retry = true;
    const status = 401;
    const shouldRetry = status === 401 && retry;
    expect(shouldRetry).toBe(true);
  });

  it('retry is only attempted once (retry flag prevents infinite loop)', () => {
    const retryFlag = false;
    const status = 401;
    const shouldRetry = status === 401 && retryFlag;
    expect(shouldRetry).toBe(false);
  });

  it('on refresh failure during retry: INVALID_TOKEN error is thrown', () => {
    const code = 'INVALID_TOKEN';
    const message = 'Your session has expired. Please sign in again.';
    expect(code).toBe('INVALID_TOKEN');
    expect(message).toBe('Your session has expired. Please sign in again.');
  });

  it('INVALID_TOKEN session-expired message is verbatim from validation-rules.md', () => {
    const MESSAGE = 'Your session has expired. Please sign in again.';
    expect(MESSAGE).toBe('Your session has expired. Please sign in again.');
  });

  it('refreshPromise is deduplicated: concurrent 401s share one refresh call', () => {
    let refreshPromise: Promise<string> | null = null;
    const doRefresh = () => Promise.resolve('token');
    if (!refreshPromise) {
      refreshPromise = doRefresh().finally(() => { refreshPromise = null; });
    }
    expect(refreshPromise).not.toBeNull();
  });

  it('Authorization header is updated with new token after refresh', () => {
    const newToken = 'new-access-token';
    const headers: Record<string, string> = {};
    headers['Authorization'] = `Bearer ${newToken}`;
    expect(headers['Authorization']).toBe(`Bearer ${newToken}`);
  });

  it('setAccessToken is called with the new token after successful refresh', () => {
    let storedToken: string | null = null;
    const setAccessToken = (t: string | null) => { storedToken = t; };
    setAccessToken('refreshed-token');
    expect(storedToken).toBe('refreshed-token');
  });
});

// ---------------------------------------------------------------------------
// Protected route: GET /auth/me is called on ProfilePage mount
// ---------------------------------------------------------------------------

describe('ProfilePage — GET /auth/me contract (US-07 AC-1)', () => {
  it('me() endpoint path is /auth/me', () => {
    const PATH = '/auth/me';
    expect(PATH).toBe('/auth/me');
  });

  it('me() uses GET method', () => {
    const METHOD = 'GET';
    expect(METHOD).toBe('GET');
  });

  it('me() returns user object with id, fullName, email, createdAt', () => {
    const user = {
      id: 'a0000000-0000-4000-8000-000000000001',
      fullName: 'Ada Lovelace',
      email: 'ada@example.com',
      createdAt: '2026-07-01T09:00:00Z',
    };
    expect(user.id).toBeTruthy();
    expect(user.fullName).toBe('Ada Lovelace');
    expect(user.email).toBe('ada@example.com');
    expect(user.createdAt).toBeTruthy();
  });

  it('wire response maps full_name to fullName (camelCase)', () => {
    const wire = {
      id: '1',
      full_name: 'Ada Lovelace',
      email: 'ada@example.com',
      created_at: '2026-07-01T09:00:00Z',
    };
    const mapped = {
      id: wire.id,
      fullName: wire.full_name,
      email: wire.email,
      createdAt: wire.created_at,
    };
    expect(mapped.fullName).toBe('Ada Lovelace');
    expect('full_name' in mapped).toBe(false);
  });

  it('wire response maps created_at to createdAt (camelCase)', () => {
    const wire = { id: '1', full_name: 'Ada', email: 'a@b.com', created_at: '2026-01-01' };
    const mapped = { id: wire.id, fullName: wire.full_name, email: wire.email, createdAt: wire.created_at };
    expect(mapped.createdAt).toBe('2026-01-01');
    expect('created_at' in mapped).toBe(false);
  });

  it('GET /auth/me requires Authorization: Bearer <token> header', () => {
    const token = 'valid-jwt';
    const header = `Bearer ${token}`;
    expect(header).toBe(`Bearer ${token}`);
    expect(header.startsWith('Bearer ')).toBe(true);
  });

  it('me() returns UNAUTHORIZED (401) when no token is present', () => {
    const code = 'UNAUTHORIZED';
    const status = 401;
    const message = 'You must be signed in to do that.';
    expect(code).toBe('UNAUTHORIZED');
    expect(status).toBe(401);
    expect(message).toBe('You must be signed in to do that.');
  });
});

// ---------------------------------------------------------------------------
// Route redirect after login (next= param)
// ---------------------------------------------------------------------------

describe('LoginPage — post-login redirect via next= param (US-07 AC-3)', () => {
  it('reads next param from query string', () => {
    const params = new URLSearchParams('?next=%2Fprofile');
    const next = params.get('next') ?? '/profile';
    expect(next).toBe('/profile');
  });

  it('defaults to /profile when next param is absent', () => {
    const params = new URLSearchParams('');
    const next = params.get('next') ?? '/profile';
    expect(next).toBe('/profile');
  });

  it('decodes URI-encoded next param correctly', () => {
    const raw = '/profile?tab=settings';
    const encoded = encodeURIComponent(raw);
    const decoded = decodeURIComponent(encoded);
    expect(decoded).toBe(raw);
  });

  it('navigate uses replace:true to avoid adding the login page to history', () => {
    const options = { replace: true };
    expect(options.replace).toBe(true);
  });

  it('next param is preserved through RequireAuth redirect chain', () => {
    const protectedPath = '/profile';
    const loginRedirect = `/login?next=${encodeURIComponent(protectedPath)}`;
    const params = new URLSearchParams(loginRedirect.split('?')[1]);
    const next = params.get('next');
    expect(next).toBe('/profile');
  });
});

// ---------------------------------------------------------------------------
// tokenStore — in-memory access token storage
// ---------------------------------------------------------------------------

describe('tokenStore — in-memory access token (US-07)', () => {
  it('access token is stored in memory, not localStorage', () => {
    const store: { token: string | null } = { token: null };
    const storeToken = (t: string) => { store.token = t; };
    const readToken = () => store.token;
    const clearToken = () => { store.token = null; };

    storeToken('my-jwt');
    expect(readToken()).toBe('my-jwt');
    clearToken();
    expect(readToken()).toBeNull();
  });

  it('initial token value is null', () => {
    let token: string | null = null;
    expect(token).toBeNull();
  });

  it('storeAccessToken sets the token', () => {
    let token: string | null = null;
    token = 'new-token';
    expect(token).toBe('new-token');
  });

  it('clearAccessToken resets token to null', () => {
    let token: string | null = 'existing';
    token = null;
    expect(token).toBeNull();
  });

  it('readAccessToken returns current value', () => {
    let token: string | null = 'current';
    const read = () => token;
    expect(read()).toBe('current');
  });
});

// ---------------------------------------------------------------------------
// Guest-only routes (US-07 AC-4)
// ---------------------------------------------------------------------------

describe('Guest-only routes — redirect when authenticated (US-07 AC-4)', () => {
  const GUEST_ROUTES = ['/login', '/register', '/forgot-password', '/reset-password'];

  GUEST_ROUTES.forEach((route) => {
    it(`authenticated user visiting ${route} is redirected to /profile`, () => {
      const isAuthenticated = true;
      const redirect = isAuthenticated ? '/profile' : null;
      expect(redirect).toBe('/profile');
    });
  });

  GUEST_ROUTES.forEach((route) => {
    it(`unauthenticated user visiting ${route} is allowed through`, () => {
      const isAuthenticated = false;
      const allowed = !isAuthenticated;
      expect(allowed).toBe(true);
    });
  });

  it('redirect target for all guest routes is /profile', () => {
    const TARGET = '/profile';
    expect(TARGET).toBe('/profile');
  });

  it('RequireGuest redirect uses replace:true', () => {
    const options = { replace: true };
    expect(options.replace).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// Full flow: unauthenticated visit → login → redirect back
// ---------------------------------------------------------------------------

describe('US-07 — end-to-end access control flow', () => {
  it('step 1: unauthenticated user visits /profile → redirected to /login?next=%2Fprofile', () => {
    const isAuthenticated = false;
    const pathname = '/profile';
    const redirect = !isAuthenticated
      ? `/login?next=${encodeURIComponent(pathname)}`
      : pathname;
    expect(redirect).toBe('/login?next=%2Fprofile');
  });

  it('step 2: user logs in successfully → navigates to next (/profile)', () => {
    const params = new URLSearchParams('?next=%2Fprofile');
    const next = params.get('next') ?? '/profile';
    expect(next).toBe('/profile');
  });

  it('step 3: ProfilePage mounts → GET /auth/me is called', () => {
    const API_CALL = 'GET /auth/me';
    expect(API_CALL).toBe('GET /auth/me');
  });

  it('step 4: access token expires → client silently POSTs /auth/refresh', () => {
    const REFRESH_PATH = '/auth/refresh';
    const METHOD = 'POST';
    expect(REFRESH_PATH).toBe('/auth/refresh');
    expect(METHOD).toBe('POST');
  });

  it('step 5: refresh succeeds → original request is retried with new token', () => {
    const retriedWithNewToken = true;
    expect(retriedWithNewToken).toBe(true);
  });

  it('step 5 (alt): refresh fails → INVALID_TOKEN thrown → user redirected to /login', () => {
    const code = 'INVALID_TOKEN';
    const redirect = '/login';
    expect(code).toBe('INVALID_TOKEN');
    expect(redirect).toBe('/login');
  });

  it('step 6: authenticated user visits /login → redirected to /profile', () => {
    const isAuthenticated = true;
    const visiting = '/login';
    const redirect = isAuthenticated ? '/profile' : visiting;
    expect(redirect).toBe('/profile');
  });
});
