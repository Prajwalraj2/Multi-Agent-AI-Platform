/**
 * Recent Activity Component
 * 
 * Displays recent tasks and their statuses.
 */

"use client";

import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { API_ROUTES, PROTECTED_ROUTES } from "@/config/routes";
import { StatusBadge } from "@/components/shared/status-badge";
import { formatRelativeTime } from "@/lib/utils/format";
import type { Task, PaginatedResponse } from "@/types";
import { ArrowRight, ListTodo } from "lucide-react";

export function RecentActivity() {
  const { data, isLoading } = useQuery<PaginatedResponse<Task>>({
    queryKey: ["recent-tasks"],
    queryFn: async () => {
      const response = await apiClient.get(API_ROUTES.tasks, {
        params: { page: 1, page_size: 5 },
      });
      return response.data;
    },
  });

  if (isLoading) {
    return <RecentActivitySkeleton />;
  }

  const tasks = data?.items || [];

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">
          <ListTodo className="h-5 w-5" />
          Recent Activity
        </CardTitle>
        <Button variant="ghost" size="sm" asChild>
          <Link href={PROTECTED_ROUTES.tasks}>
            View all
            <ArrowRight className="ml-1 h-4 w-4" />
          </Link>
        </Button>
      </CardHeader>
      <CardContent>
        {tasks.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-8 text-center">
            <ListTodo className="h-12 w-12 text-muted-foreground mb-4" />
            <p className="text-muted-foreground">No recent tasks</p>
            <Button variant="outline" className="mt-4" asChild>
              <Link href={PROTECTED_ROUTES.tasks}>Create a task</Link>
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {tasks.map((task) => (
              <div
                key={task.id}
                className="flex items-center justify-between py-2"
              >
                <div className="flex-1 min-w-0">
                  <Link
                    href={PROTECTED_ROUTES.taskDetail(task.id)}
                    className="font-medium hover:underline truncate block"
                  >
                    {task.title}
                  </Link>
                  <p className="text-sm text-muted-foreground">
                    {formatRelativeTime(task.created_at)}
                  </p>
                </div>
                <StatusBadge status={task.status} />
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function RecentActivitySkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-6 w-32" />
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="flex items-center justify-between py-2">
              <div className="space-y-2">
                <Skeleton className="h-4 w-48" />
                <Skeleton className="h-3 w-24" />
              </div>
              <Skeleton className="h-6 w-20" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
