/**
 * Authentication Type Definitions
 * 
 * Types for authentication flows including login, registration,
 * session management, and token handling.
 */

import type { User, Organization, Membership } from "./api";

/** Login request payload */
export interface LoginRequest {
  email: string;
  password: string;
}

/** Registration request payload */
export interface RegisterRequest {
  email: string;
  password: string;
  full_name?: string;
}

/** Token response from authentication */
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

/** Full authentication response including user data */
export interface AuthResponse {
  user: User;
  tokens: TokenResponse;
  organizations: Membership[];
}

/** Forgot password request */
export interface ForgotPasswordRequest {
  email: string;
}

/** Reset password request */
export interface ResetPasswordRequest {
  token: string;
  new_password: string;
}

/** Change password request */
export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

/** Session state in auth store */
export interface Session {
  user: User;
  accessToken: string;
  refreshToken: string;
  expiresAt: number;
  currentOrganization: Organization | null;
  organizations: Membership[];
}

/** Auth store state */
export interface AuthState {
  session: Session | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

/** Auth store actions */
export interface AuthActions {
  login: (credentials: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => void;
  refreshTokens: () => Promise<void>;
  setCurrentOrganization: (org: Organization) => void;
  clearError: () => void;
  checkAuth: () => Promise<void>;
}
