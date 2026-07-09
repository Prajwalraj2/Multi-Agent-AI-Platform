/**
 * Authentication API Functions
 * 
 * API calls for authentication endpoints including login,
 * register, password reset, and user profile.
 */

import { apiClient, setTokens } from "@/lib/api";
import { API_ROUTES } from "@/config/routes";
import type { User } from "@/types/api";
import type { 
  LoginRequest, 
  RegisterRequest, 
  ForgotPasswordRequest,
  ResetPasswordRequest,
} from "@/types/auth";

interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

interface RegisterResponse {
  access_token: string;
  refresh_token: string;
  user: User;
}

/** Login with email and password */
export async function login(credentials: LoginRequest): Promise<LoginResponse> {
  const response = await apiClient.post<LoginResponse>(API_ROUTES.login, credentials);
  const { access_token, refresh_token } = response.data;
  setTokens(access_token, refresh_token);
  return response.data;
}

/** Register a new user */
export async function register(data: RegisterRequest): Promise<RegisterResponse> {
  const response = await apiClient.post<RegisterResponse>(API_ROUTES.register, data);
  const { access_token, refresh_token } = response.data;
  setTokens(access_token, refresh_token);
  return response.data;
}

/** Get current user profile */
export async function getCurrentUser(): Promise<User> {
  const response = await apiClient.get<User>(API_ROUTES.me);
  return response.data;
}

/** Request password reset email */
export async function forgotPassword(data: ForgotPasswordRequest): Promise<void> {
  await apiClient.post(API_ROUTES.forgotPassword, data);
}

/** Reset password with token */
export async function resetPassword(data: ResetPasswordRequest): Promise<void> {
  await apiClient.post(API_ROUTES.resetPassword, data);
}

/** Logout (invalidate refresh token) */
export async function logout(): Promise<void> {
  try {
    await apiClient.post(API_ROUTES.logout);
  } catch {
    // Ignore errors on logout
  }
}
