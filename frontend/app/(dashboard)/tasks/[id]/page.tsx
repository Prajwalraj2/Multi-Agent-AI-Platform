/**
 * Task Detail Page
 */

"use client";

import { use } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/shared/page-header";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useTask, useTaskLogs, useExecuteTask, useCancelTask, useRetryTask } from "@/features/tasks";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatDateTime, formatRelativeTime, formatDuration } from "@/lib/utils/format";
import {
  Play,
  XCircle,
  RotateCcw,
  Clock,
  Bot,
  FileText,
  Terminal,
  Coins,
} from "lucide-react";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function TaskDetailPage({ params }: PageProps) {
  const { id } = use(params);
  const { data: task, isLoading, error } = useTask(id);
  const { data: logsData } = useTaskLogs(id);
  const executeTask = useExecuteTask();
  const cancelTask = useCancelTask();
  const retryTask = useRetryTask();

  if (isLoading) {
    return <PageLoading message="Loading task..." />;
  }

  if (error || !task) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <p className="text-muted-foreground">Task not found</p>
        <Button variant="outline" className="mt-4" asChild>
          <Link href={PROTECTED_ROUTES.tasks}>Back to Tasks</Link>
        </Button>
      </div>
    );
  }

  const logs = logsData?.items || [];
  const canExecute = task.status === "queued";
  const canCancel = ["queued", "running"].includes(task.status);
  const canRetry = task.status === "failed";

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={task.title}>
        <div className="flex items-center gap-2">
          <StatusBadge status={task.status} />
          {canExecute && (
            <Button onClick={() => executeTask.mutate(task.id)}>
              <Play className="mr-2 h-4 w-4" />
              Execute
            </Button>
          )}
          {canCancel && (
            <Button
              variant="outline"
              onClick={() => cancelTask.mutate({ id: task.id })}
            >
              <XCircle className="mr-2 h-4 w-4" />
              Cancel
            </Button>
          )}
          {canRetry && (
            <Button onClick={() => retryTask.mutate(task.id)}>
              <RotateCcw className="mr-2 h-4 w-4" />
              Retry
            </Button>
          )}
        </div>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Description */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                Description
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">
                {task.description || "No description provided"}
              </p>
            </CardContent>
          </Card>

          {/* Output */}
          {task.output_data && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Terminal className="h-5 w-5" />
                  Output
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-[300px]">
                  <pre className="text-sm whitespace-pre-wrap bg-muted p-4 rounded-lg">
                    {typeof task.output_data === "string"
                      ? task.output_data
                      : JSON.stringify(task.output_data, null, 2)}
                  </pre>
                </ScrollArea>
              </CardContent>
            </Card>
          )}

          {/* Error */}
          {task.error_message && (
            <Card className="border-destructive">
              <CardHeader>
                <CardTitle className="text-destructive">Error</CardTitle>
              </CardHeader>
              <CardContent>
                <pre className="text-sm text-destructive whitespace-pre-wrap bg-destructive/10 p-4 rounded-lg">
                  {task.error_message}
                </pre>
              </CardContent>
            </Card>
          )}

          {/* Logs */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Terminal className="h-5 w-5" />
                Execution Logs
              </CardTitle>
            </CardHeader>
            <CardContent>
              {logs.length === 0 ? (
                <p className="text-muted-foreground text-center py-8">
                  No logs available
                </p>
              ) : (
                <ScrollArea className="h-[300px]">
                  <div className="space-y-2">
                    {logs.map((log) => (
                      <div
                        key={log.id}
                        className="flex gap-2 text-sm border-l-2 pl-3 py-1"
                        style={{
                          borderColor:
                            log.level === "error"
                              ? "hsl(var(--destructive))"
                              : log.level === "warning"
                              ? "hsl(var(--warning))"
                              : "hsl(var(--muted))",
                        }}
                      >
                        <span className="text-muted-foreground whitespace-nowrap">
                          {formatDateTime(log.created_at)}
                        </span>
                        <Badge
                          variant={
                            log.level === "error"
                              ? "destructive"
                              : log.level === "warning"
                              ? "secondary"
                              : "outline"
                          }
                          className="text-xs"
                        >
                          {log.level}
                        </Badge>
                        <span>{log.message}</span>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Details */}
          <Card>
            <CardHeader>
              <CardTitle>Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Type</span>
                <Badge variant="outline">{task.task_type}</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Priority</span>
                <StatusBadge status={task.priority} />
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Agent</span>
                <Link
                  href={PROTECTED_ROUTES.agentDetail(task.agent_id)}
                  className="text-primary hover:underline flex items-center gap-1"
                >
                  <Bot className="h-4 w-4" />
                  View
                </Link>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Retries</span>
                <span>{task.retries} / {task.max_retries}</span>
              </div>
            </CardContent>
          </Card>

          {/* Metrics */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Coins className="h-5 w-5" />
                Metrics
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Duration</span>
                <span>{task.duration_seconds ? formatDuration(task.duration_seconds) : "-"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Tokens Used</span>
                <span>{task.tokens_used.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Cost</span>
                <span>${task.cost_usd.toFixed(4)}</span>
              </div>
            </CardContent>
          </Card>

          {/* Timestamps */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5" />
                Timeline
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <span className="text-sm text-muted-foreground">Created</span>
                <p className="font-medium">{formatDateTime(task.created_at)}</p>
              </div>
              {task.started_at && (
                <div>
                  <span className="text-sm text-muted-foreground">Started</span>
                  <p className="font-medium">{formatDateTime(task.started_at)}</p>
                </div>
              )}
              {task.completed_at && (
                <div>
                  <span className="text-sm text-muted-foreground">Completed</span>
                  <p className="font-medium">{formatDateTime(task.completed_at)}</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
