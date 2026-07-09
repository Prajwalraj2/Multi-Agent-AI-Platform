/**
 * Navigation Configuration
 * 
 * Defines the sidebar navigation structure for the dashboard.
 * Icons are from lucide-react.
 */

import {
  LayoutDashboard,
  Bot,
  ListTodo,
  ShieldCheck,
  Calendar,
  BarChart3,
  Settings,
  Bell,
  type LucideIcon,
} from "lucide-react";
import { PROTECTED_ROUTES } from "./routes";

export interface NavItem {
  title: string;
  href: string;
  icon: LucideIcon;
  badge?: number;
  disabled?: boolean;
  children?: Omit<NavItem, "icon" | "children">[];
}

/** Main sidebar navigation items */
export const mainNavItems: NavItem[] = [
  {
    title: "Dashboard",
    href: PROTECTED_ROUTES.dashboard,
    icon: LayoutDashboard,
  },
  {
    title: "Agents",
    href: PROTECTED_ROUTES.agents,
    icon: Bot,
  },
  {
    title: "Tasks",
    href: PROTECTED_ROUTES.tasks,
    icon: ListTodo,
  },
  {
    title: "Approvals",
    href: PROTECTED_ROUTES.approvals,
    icon: ShieldCheck,
  },
  {
    title: "Schedules",
    href: PROTECTED_ROUTES.schedules,
    icon: Calendar,
  },
  {
    title: "Analytics",
    href: PROTECTED_ROUTES.analytics,
    icon: BarChart3,
    children: [
      { title: "Overview", href: PROTECTED_ROUTES.analytics },
      { title: "Agents", href: PROTECTED_ROUTES.analyticsAgents },
      { title: "Tasks", href: PROTECTED_ROUTES.analyticsTasks },
      { title: "Usage", href: PROTECTED_ROUTES.analyticsUsage },
    ],
  },
];

/** Bottom sidebar navigation items */
export const bottomNavItems: NavItem[] = [
  {
    title: "Notifications",
    href: PROTECTED_ROUTES.settingsNotifications,
    icon: Bell,
  },
  {
    title: "Settings",
    href: PROTECTED_ROUTES.settings,
    icon: Settings,
    children: [
      { title: "Profile", href: PROTECTED_ROUTES.settingsProfile },
      { title: "Organization", href: PROTECTED_ROUTES.settingsOrganization },
      { title: "Team", href: PROTECTED_ROUTES.settingsTeam },
      { title: "Billing", href: PROTECTED_ROUTES.settingsBilling },
    ],
  },
];
