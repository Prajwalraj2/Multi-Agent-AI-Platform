/**
 * Site Configuration
 * 
 * Metadata and configuration for the application including
 * SEO, social, and branding information.
 */

import { env } from "./env";

export const siteConfig = {
  name: env.appName,
  description: "AI-powered multi-agent platform for autonomous business operations",
  url: env.appUrl,
  
  /** OG image for social sharing */
  ogImage: `${env.appUrl}/og-image.png`,
  
  /** Social links */
  links: {
    twitter: "https://twitter.com/macp",
    github: "https://github.com/macp",
    docs: `${env.appUrl}/docs`,
  },
  
  /** Creator/author info */
  creator: "MACP Team",
  
  /** Keywords for SEO */
  keywords: [
    "AI agents",
    "multi-agent",
    "automation",
    "enterprise AI",
    "autonomous agents",
    "business automation",
  ] as string[],
};

export type SiteConfig = typeof siteConfig;
