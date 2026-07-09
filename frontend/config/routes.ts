/**
 * Route Configuration
 * 
 * Centralized route definitions for consistent navigation.
 * Use these constants instead of hardcoding route strings.
 */

/** Public routes (no authentication required) */
export const PUBLIC_ROUTES = {
  home: "/",
  login: "/login",
  register: "/register",
  forgotPassword: "/forgot-password",
  resetPassword: "/reset-password",
  pricing: "/pricing",
  features: "/features",
  about: "/about",
} as const;

/** Protected routes (authentication required) */
export const PROTECTED_ROUTES = {
  dashboard: "/dashboard",
  
  // Agents
  agents: "/agents",
  agentNew: "/agents/new",
  agentDetail: (id: string) => `/agents/${id}`,
  agentEdit: (id: string) => `/agents/${id}/edit`,
  agentLogs: (id: string) => `/agents/${id}/logs`,
  agentSettings: (id: string) => `/agents/${id}/settings`,
  
  // Tasks
  tasks: "/tasks",
  taskDetail: (id: string) => `/tasks/${id}`,
  
  // Approvals
  approvals: "/approvals",
  approvalDetail: (id: string) => `/approvals/${id}`,
  
  // Schedules
  schedules: "/schedules",
  scheduleNew: "/schedules/new",
  scheduleDetail: (id: string) => `/schedules/${id}`,
  
  // Analytics
  analytics: "/analytics",
  analyticsAgents: "/analytics/agents",
  analyticsTasks: "/analytics/tasks",
  analyticsUsage: "/analytics/usage",
  
  // Settings
  settings: "/settings",
  settingsProfile: "/settings/profile",
  settingsOrganization: "/settings/organization",
  settingsTeam: "/settings/team",
  settingsBilling: "/settings/billing",
  settingsNotifications: "/settings/notifications",
} as const;

/** API endpoint paths (relative to API_URL) */
export const API_ROUTES = {
  // Auth
  login: "/auth/login",
  register: "/auth/register",
  logout: "/auth/logout",
  refreshToken: "/auth/refresh",
  forgotPassword: "/auth/forgot-password",
  resetPassword: "/auth/reset-password",
  me: "/auth/me",
  
  // Users
  users: "/users",
  userById: (id: string) => `/users/${id}`,
  
  // Organizations
  organizations: "/organizations",
  organizationById: (id: string) => `/organizations/${id}`,
  organizationMembers: (id: string) => `/organizations/${id}/members`,
  
  // Agents
  agents: "/agents",
  agentById: (id: string) => `/agents/${id}`,
  agentVersions: (id: string) => `/agents/${id}/versions`,
  agentClone: (id: string) => `/agents/${id}/clone`,
  
  // Tasks
  tasks: "/tasks",
  taskById: (id: string) => `/tasks/${id}`,
  taskExecute: (id: string) => `/tasks/${id}/execute`,
  taskCancel: (id: string) => `/tasks/${id}/cancel`,
  taskRetry: (id: string) => `/tasks/${id}/retry`,
  taskLogs: (id: string) => `/tasks/${id}/logs`,
  taskStats: "/tasks/stats",
  
  // Approvals
  approvals: "/approvals",
  approvalById: (id: string) => `/approvals/${id}`,
  approvalApprove: (id: string) => `/approvals/${id}/approve`,
  approvalReject: (id: string) => `/approvals/${id}/reject`,
  
  // Schedules
  schedules: "/schedules",
  scheduleById: (id: string) => `/schedules/${id}`,
  
  // Notifications
  notifications: "/notifications",
  notificationById: (id: string) => `/notifications/${id}`,
  notificationPreferences: "/notifications/preferences",
  notificationMarkRead: (id: string) => `/notifications/${id}/read`,
  notificationMarkAllRead: "/notifications/read-all",
  
  // Analytics
  analyticsDashboard: "/analytics/dashboard",
  analyticsAgents: "/analytics/agents",
  analyticsTasks: "/analytics/tasks",
  analyticsUsage: "/analytics/usage",
} as const;

/** Routes that should redirect to dashboard if authenticated */
export const AUTH_ROUTES = [
  PUBLIC_ROUTES.login,
  PUBLIC_ROUTES.register,
  PUBLIC_ROUTES.forgotPassword,
  PUBLIC_ROUTES.resetPassword,
];

/** Check if a route requires authentication */
export function isProtectedRoute(pathname: string): boolean {
  return pathname.startsWith("/dashboard") ||
         pathname.startsWith("/agents") ||
         pathname.startsWith("/tasks") ||
         pathname.startsWith("/approvals") ||
         pathname.startsWith("/schedules") ||
         pathname.startsWith("/analytics") ||
         pathname.startsWith("/settings");
}
