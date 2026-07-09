/**
 * Dashboard Page
 * 
 * Main dashboard with overview stats, recent activity, and quick actions.
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { DashboardStats } from "@/features/dashboard/components/dashboard-stats";
import { RecentActivity } from "@/features/dashboard/components/recent-activity";
import { QuickActions } from "@/features/dashboard/components/quick-actions";

export const metadata: Metadata = {
  title: "Dashboard | MACP",
  description: "Your AI agent dashboard overview",
};

export default function DashboardPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Dashboard"
        description="Overview of your AI agents and operations"
      />
      
      {/* Quick Actions */}
      <QuickActions />
      
      {/* Stats Grid */}
      <DashboardStats />
      
      {/* Recent Activity */}
      <RecentActivity />
    </div>
  );
}
