/**
 * Task List Component
 * 
 * Displays tasks in a table format with status and actions.
 */

"use client";

import { useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { EmptyState } from "@/components/shared/empty-state";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useTasks, useExecuteTask, useCancelTask, useRetryTask } from "../hooks/use-tasks";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatRelativeTime, formatDuration } from "@/lib/utils/format";
import type { TaskFilters } from "../api/tasks";
import { ListTodo, MoreVertical, Play, XCircle, RotateCcw, Eye } from "lucide-react";

interface TaskListProps {
  initialFilters?: TaskFilters;
}

export function TaskList({ initialFilters = {} }: TaskListProps) {
  const [filters, setFilters] = useState<TaskFilters>({
    page: 1,
    page_size: 20,
    ...initialFilters,
  });
  
  const { data, isLoading, error } = useTasks(filters);
  const executeTask = useExecuteTask();
  const cancelTask = useCancelTask();
  const retryTask = useRetryTask();

  if (isLoading) {
    return <PageLoading message="Loading tasks..." />;
  }

  if (error) {
    return (
      <EmptyState
        icon={ListTodo}
        title="Failed to load tasks"
        description="There was an error loading tasks. Please try again."
        action={{
          label: "Retry",
          onClick: () => window.location.reload(),
        }}
      />
    );
  }

  const tasks = data?.items || [];

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Tasks</CardTitle>
        <div className="flex items-center gap-2">
          <Select
            value={filters.status || "all"}
            onValueChange={(value) =>
              value && setFilters({ ...filters, status: value === "all" ? undefined : value })
            }
          >
            <SelectTrigger className="w-[140px]">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              <SelectItem value="pending">Pending</SelectItem>
              <SelectItem value="queued">Queued</SelectItem>
              <SelectItem value="running">Running</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
              <SelectItem value="failed">Failed</SelectItem>
              <SelectItem value="cancelled">Cancelled</SelectItem>
            </SelectContent>
          </Select>
          <Select
            value={filters.priority || "all"}
            onValueChange={(value) =>
              value && setFilters({ ...filters, priority: value === "all" ? undefined : value })
            }
          >
            <SelectTrigger className="w-[130px]">
              <SelectValue placeholder="Priority" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Priorities</SelectItem>
              <SelectItem value="low">Low</SelectItem>
              <SelectItem value="medium">Medium</SelectItem>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="critical">Critical</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </CardHeader>
      <CardContent>
        {tasks.length === 0 ? (
          <EmptyState
            icon={ListTodo}
            title="No tasks found"
            description="Create a task to get started."
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Title</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Priority</TableHead>
                <TableHead>Duration</TableHead>
                <TableHead>Created</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {tasks.map((task) => (
                <TableRow key={task.id}>
                  <TableCell>
                    <Link
                      href={PROTECTED_ROUTES.taskDetail(task.id)}
                      className="font-medium hover:underline"
                    >
                      {task.title}
                    </Link>
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={task.status} />
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={task.priority} />
                  </TableCell>
                  <TableCell>
                    {task.duration_seconds
                      ? formatDuration(task.duration_seconds)
                      : "-"}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {formatRelativeTime(task.created_at)}
                  </TableCell>
                  <TableCell className="text-right">
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon">
                          <MoreVertical className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem asChild>
                          <Link href={PROTECTED_ROUTES.taskDetail(task.id)}>
                            <Eye className="mr-2 h-4 w-4" />
                            View Details
                          </Link>
                        </DropdownMenuItem>
                        {task.status === "queued" && (
                          <DropdownMenuItem
                            onClick={() => executeTask.mutate(task.id)}
                          >
                            <Play className="mr-2 h-4 w-4" />
                            Execute
                          </DropdownMenuItem>
                        )}
                        {["queued", "running"].includes(task.status) && (
                          <DropdownMenuItem
                            onClick={() => cancelTask.mutate({ id: task.id })}
                          >
                            <XCircle className="mr-2 h-4 w-4" />
                            Cancel
                          </DropdownMenuItem>
                        )}
                        {task.status === "failed" && (
                          <DropdownMenuItem
                            onClick={() => retryTask.mutate(task.id)}
                          >
                            <RotateCcw className="mr-2 h-4 w-4" />
                            Retry
                          </DropdownMenuItem>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
