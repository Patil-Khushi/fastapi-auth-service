// Access token stored in memory only (not localStorage/sessionStorage).
// Refresh token is stored in an httpOnly cookie managed by the server.

let _accessToken: string | null = null;

export function storeAccessToken(token: string): void {
  _accessToken = token;
}

export function clearAccessToken(): void {
  _accessToken = null;
}

export function readAccessToken(): string | null {
  return _accessToken;
}
