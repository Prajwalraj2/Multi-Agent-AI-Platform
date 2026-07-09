/**
 * Authentication Store
 * 
 * Zustand store for managing authentication state including
 * user session, tokens, and organization context.
 */

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import { apiClient, setTokens, clearTokens, getApiErrorMessage } from "@/lib/api";
import { API_ROUTES } from "@/config/routes";
import type { User, Organization, Membership } from "@/types/api";
import type { LoginRequest, RegisterRequest } from "@/types/auth";

interface AuthState {
  user: User | null;
  currentOrganization: Organization | null;
  organizations: Membership[];
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

interface AuthActions {
  login: (credentials: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => void;
  fetchUser: () => Promise<void>;
  refreshUser: () => Promise<void>;
  setCurrentOrganization: (org: Organization) => void;
  clearError: () => void;
  reset: () => void;
}

type AuthStore = AuthState & AuthActions;

const initialState: AuthState = {
  user: null,
  currentOrganization: null,
  organizations: [],
  isAuthenticated: false,
  isLoading: false,
  error: null,
};

export const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      ...initialState,

      login: async (credentials: LoginRequest) => {
        set({ isLoading: true, error: null });
        
        try {
          // Login to get tokens
          const loginResponse = await apiClient.post(API_ROUTES.login, credentials);
          const { access_token, refresh_token } = loginResponse.data;
          setTokens(access_token, refresh_token);

          // Fetch user profile
          const userResponse = await apiClient.get(API_ROUTES.me);
          const user = userResponse.data;

          // Fetch user's organizations
          const orgsResponse = await apiClient.get("/organizations");
          const orgData = orgsResponse.data.items || [];
          
          // Map to Membership format
          const organizations: Membership[] = orgData.map((org: { id: string; name: string; slug: string; role: string; is_default?: boolean }) => ({
            id: org.id,
            user_id: user.id,
            organization_id: org.id,
            role: org.role,
            is_default: org.is_default || false,
            created_at: new Date().toISOString(),
            organization: {
              id: org.id,
              name: org.name,
              slug: org.slug,
              description: null,
              logo_url: null,
              website: null,
              is_active: true,
              settings: {},
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
          }));

          // Set current organization (first one or default)
          const currentOrg = organizations.length > 0 
            ? organizations.find(m => m.is_default)?.organization || organizations[0].organization
            : null;

          set({
            user,
            organizations,
            currentOrganization: currentOrg || null,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (error) {
          set({
            isLoading: false,
            error: getApiErrorMessage(error),
            isAuthenticated: false,
          });
          throw error;
        }
      },

      register: async (data: RegisterRequest) => {
        set({ isLoading: true, error: null });
        
        try {
          const response = await apiClient.post(API_ROUTES.register, data);
          const { access_token, refresh_token, user } = response.data;
          setTokens(access_token, refresh_token);

          set({
            user,
            organizations: [],
            currentOrganization: null,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (error) {
          set({
            isLoading: false,
            error: getApiErrorMessage(error),
          });
          throw error;
        }
      },

      logout: () => {
        clearTokens();
        set(initialState);
      },

      fetchUser: async () => {
        set({ isLoading: true });
        
        try {
          const userResponse = await apiClient.get(API_ROUTES.me);
          const user = userResponse.data;

          const orgsResponse = await apiClient.get("/organizations");
          const orgData = orgsResponse.data.items || [];
          
          // Map to Membership format
          const organizations: Membership[] = orgData.map((org: { id: string; name: string; slug: string; role: string; is_default?: boolean }) => ({
            id: org.id,
            user_id: user.id,
            organization_id: org.id,
            role: org.role,
            is_default: org.is_default || false,
            created_at: new Date().toISOString(),
            organization: {
              id: org.id,
              name: org.name,
              slug: org.slug,
              description: null,
              logo_url: null,
              website: null,
              is_active: true,
              settings: {},
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
          }));

          const currentOrg = get().currentOrganization || 
            (organizations.length > 0 
              ? organizations.find(m => m.is_default)?.organization || organizations[0].organization
              : null);

          set({
            user,
            organizations,
            currentOrganization: currentOrg || null,
            isAuthenticated: true,
            isLoading: false,
          });
        } catch {
          set({
            ...initialState,
            isLoading: false,
          });
        }
      },

      setCurrentOrganization: (org: Organization) => {
        set({ currentOrganization: org });
      },

      refreshUser: async () => {
        try {
          const userResponse = await apiClient.get(API_ROUTES.me);
          set({ user: userResponse.data });
        } catch {
          // Ignore errors during refresh
        }
      },

      clearError: () => {
        set({ error: null });
      },

      reset: () => {
        clearTokens();
        set(initialState);
      },
    }),
    {
      name: "macp-auth",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        currentOrganization: state.currentOrganization,
        organizations: state.organizations,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

/** Hook to check if user is authenticated */
export function useIsAuthenticated(): boolean {
  return useAuthStore((state) => state.isAuthenticated);
}

/** Hook to get current user */
export function useCurrentUser(): User | null {
  return useAuthStore((state) => state.user);
}

/** Hook to get current organization */
export function useCurrentOrganization(): Organization | null {
  return useAuthStore((state) => state.currentOrganization);
}
