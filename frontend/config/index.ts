/**
 * Configuration Module
 * 
 * Central export point for all configuration files.
 */

export { env, validateEnv } from "./env";
export { siteConfig } from "./site";
export { 
  PUBLIC_ROUTES, 
  PROTECTED_ROUTES, 
  API_ROUTES,
  AUTH_ROUTES,
  isProtectedRoute,
} from "./routes";
export { mainNavItems, bottomNavItems, type NavItem } from "./navigation";
