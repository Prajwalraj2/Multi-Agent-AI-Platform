/**
 * Environment Configuration
 * 
 * Type-safe access to environment variables with validation.
 * All NEXT_PUBLIC_ prefixed variables are available in the browser.
 */

/** Environment variable configuration with defaults */
export const env = {
  /** Backend API base URL */
  apiUrl: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8005/api/v1",
  
  /** WebSocket server URL */
  wsUrl: process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8005",
  
  /** Application name */
  appName: process.env.NEXT_PUBLIC_APP_NAME || "Multi-Agentic Company Platform",
  
  /** Application URL (for OAuth callbacks, etc.) */
  appUrl: process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000",
  
  /** Feature flag: Enable WebSocket connections */
  enableWebSocket: process.env.NEXT_PUBLIC_ENABLE_WEBSOCKET === "true",
  
  /** Current environment */
  isDevelopment: process.env.NODE_ENV === "development",
  isProduction: process.env.NODE_ENV === "production",
  isTest: process.env.NODE_ENV === "test",
} as const;

/** Validate required environment variables */
export function validateEnv(): void {
  const required = ["NEXT_PUBLIC_API_URL"];
  const missing = required.filter((key) => !process.env[key]);
  
  if (missing.length > 0 && env.isProduction) {
    throw new Error(`Missing required environment variables: ${missing.join(", ")}`);
  }
}
