/**
 * Dashboard Stats Component
 * 
 * Displays key metrics in a grid of stat cards.
 */

"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { API_ROUTES } from "@/config/routes";
import type { DashboardMetrics } from "@/types/api";
import { Bot, ListTodo, CheckCircle2, AlertCircle, Clock } from "lucide-react";

export function DashboardStats() {
  const { data: metrics, isLoading } = useQuery<DashboardMetrics>({
    queryKey: ["dashboard-metrics"],
    queryFn: async () => {
      const response = await apiClient.get(API_ROUTES.analyticsDashboard);
      return response.data;
    },
  });

  if (isLoading) {
    return <DashboardStatsSkeleton />;
  }

  const stats = [
    {
      title: "Active Agents",
      value: metrics?.active_agents || 0,
      description: `${metrics?.total_agents || 0} total agents`,
      icon: Bot,
      iconClassName: "text-blue-500",
    },
    {
      title: "Tasks Today",
      value: metrics?.tasks_today || 0,
      description: `${metrics?.total_tasks || 0} total tasks`,
      icon: ListTodo,
      iconClassName: "text-purple-500",
    },
    {
      title: "Success Rate",
      value: `${(metrics?.success_rate || 0).toFixed(1)}%`,
      description: `${metrics?.completed_tasks || 0} completed`,
      icon: CheckCircle2,
      iconClassName: "text-green-500",
    },
    {
      title: "Pending Approvals",
      value: metrics?.pending_approvals || 0,
      description: "Awaiting review",
      icon: Clock,
      iconClassName: "text-amber-500",
    },
  ];

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {stats.map((stat) => (
        <Card key={stat.title}>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">{stat.title}</CardTitle>
            <stat.icon className={`h-5 w-5 ${stat.iconClassName}`} />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stat.value}</div>
            <p className="text-xs text-muted-foreground">{stat.description}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

function DashboardStatsSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <Card key={i}>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <Skeleton className="h-4 w-24" />
            <Skeleton className="h-5 w-5 rounded" />
          </CardHeader>
          <CardContent>
            <Skeleton className="h-8 w-16 mb-1" />
            <Skeleton className="h-3 w-20" />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
