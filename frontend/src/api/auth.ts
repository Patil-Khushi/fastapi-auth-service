import { apiClient } from './client';
import type {
  User,
  AuthTokens,
  RegisterRequest,
  LoginRequest,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  MessageResponse,
} from './types';

// snake_case wire shapes from the backend
interface WireAuthTokens {
  access_token: string;
  token_type: string;
}

interface WireUser {
  id: string;
  full_name: string;
  email: string;
  created_at: string;
}

interface WireTokenPair {
  access_token: string;
  token_type: string;
  user: WireUser;
}

function mapTokens(wire: WireAuthTokens): AuthTokens {
  return {
    accessToken: wire.access_token,
    tokenType: wire.token_type,
  };
}

function mapUser(wire: WireUser): User {
  return {
    id: wire.id,
    fullName: wire.full_name,
    email: wire.email,
    createdAt: wire.created_at,
  };
}

export async function register(
  data: RegisterRequest,
): Promise<{ tokens: AuthTokens; user: User }> {
  const wire = await apiClient.post<WireTokenPair>('/auth/register', {
    full_name: data.fullName,
    email: data.email,
    password: data.password,
    confirm_password: data.confirmPassword,
    accept_terms: data.acceptTerms,
  });
  return {
    tokens: mapTokens(wire),
    user: mapUser(wire.user),
  };
}

export async function login(
  data: LoginRequest,
): Promise<{ tokens: AuthTokens; user: User }> {
  const wire = await apiClient.post<WireTokenPair>('/auth/login', {
    email: data.email,
    password: data.password,
    remember_me: data.rememberMe ?? false,
  });
  return {
    tokens: mapTokens(wire),
    user: mapUser(wire.user),
  };
}

export async function logout(): Promise<void> {
  await apiClient.post<void>('/auth/logout', {});
}

export async function me(): Promise<User> {
  const wire = await apiClient.get<WireUser>('/auth/me');
  return mapUser(wire);
}

/**
 * forgotPassword — POST /auth/forgot-password
 *
 * Always returns 202 with a generic acknowledgement message.
 * The frontend shows the same success state regardless of whether
 * the email is registered (NFR-03 enumeration safety).
 */
export async function forgotPassword(
  data: ForgotPasswordRequest,
): Promise<MessageResponse> {
  return apiClient.post<MessageResponse>('/auth/forgot-password', {
    email: data.email,
  });
}

/**
 * resetPassword — POST /auth/reset-password
 *
 * Sends the raw token from the URL query parameter along with the new
 * password and its confirmation. The backend verifies the token (by
 * hashing it and looking up the hash), enforces single-use (BR-10), and
 * updates the password on success.
 *
 * Error codes:
 *   VALIDATION_ERROR — password policy / mismatch (400)
 *   INVALID_TOKEN    — token absent / expired / already used (400)
 */
export async function resetPassword(
  data: ResetPasswordRequest,
): Promise<MessageResponse> {
  return apiClient.post<MessageResponse>('/auth/reset-password', {
    token: data.token,
    password: data.password,
    confirm_password: data.confirmPassword,
  });
}

export async function refresh(): Promise<AuthTokens> {
  const wire = await apiClient.post<WireAuthTokens>('/auth/refresh', {});
  return mapTokens(wire);
}
