/**
 * Schedule Detail Page
 */

"use client";

import { use } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useSchedule, useTriggerSchedule, useToggleSchedule, useDeleteSchedule } from "@/features/schedules";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatDateTime, formatRelativeTime } from "@/lib/utils/format";
import {
  Play,
  Pause,
  Power,
  PowerOff,
  Trash2,
  Settings,
  Clock,
  Bot,
  Calendar,
} from "lucide-react";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function ScheduleDetailPage({ params }: PageProps) {
  const { id } = use(params);
  const router = useRouter();
  const { data: schedule, isLoading, error } = useSchedule(id);
  const triggerSchedule = useTriggerSchedule();
  const toggleSchedule = useToggleSchedule();
  const deleteSchedule = useDeleteSchedule();

  if (isLoading) {
    return <PageLoading message="Loading schedule..." />;
  }

  if (error || !schedule) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <p className="text-muted-foreground">Schedule not found</p>
        <Button variant="outline" className="mt-4" asChild>
          <Link href={PROTECTED_ROUTES.schedules}>Back to Schedules</Link>
        </Button>
      </div>
    );
  }

  const handleDelete = () => {
    if (confirm("Are you sure you want to delete this schedule?")) {
      deleteSchedule.mutate(schedule.id, {
        onSuccess: () => router.push(PROTECTED_ROUTES.schedules),
      });
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={schedule.name}>
        <div className="flex items-center gap-2">
          <StatusBadge status={schedule.is_enabled ? "active" : "disabled"} />
          <Button
            variant="outline"
            onClick={() => triggerSchedule.mutate(schedule.id)}
          >
            <Play className="mr-2 h-4 w-4" />
            Trigger Now
          </Button>
          {schedule.is_enabled ? (
            <>
              <Button
                variant="outline"
                onClick={() => toggleSchedule.mutate({ id: schedule.id, action: "pause" })}
              >
                <Pause className="mr-2 h-4 w-4" />
                Pause
              </Button>
              <Button
                variant="outline"
                onClick={() => toggleSchedule.mutate({ id: schedule.id, action: "disable" })}
              >
                <PowerOff className="mr-2 h-4 w-4" />
                Disable
              </Button>
            </>
          ) : (
            <Button
              onClick={() => toggleSchedule.mutate({ id: schedule.id, action: "enable" })}
            >
              <Power className="mr-2 h-4 w-4" />
              Enable
            </Button>
          )}
          <Button variant="destructive" onClick={handleDelete}>
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </Button>
        </div>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Description */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings className="h-5 w-5" />
                Configuration
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <span className="text-sm text-muted-foreground">Description</span>
                <p className="mt-1">{schedule.description || "No description"}</p>
              </div>
              <div>
                <span className="text-sm text-muted-foreground">Task Title Template</span>
                <p className="mt-1">{schedule.task_title_template || "Default"}</p>
              </div>
              <div>
                <span className="text-sm text-muted-foreground">Task Description</span>
                <p className="mt-1">{schedule.task_description || "None"}</p>
              </div>
            </CardContent>
          </Card>

          {/* Task Input */}
          {schedule.task_input && Object.keys(schedule.task_input).length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Task Input Data</CardTitle>
              </CardHeader>
              <CardContent>
                <pre className="text-sm whitespace-pre-wrap bg-muted p-4 rounded-lg overflow-auto max-h-[300px]">
                  {JSON.stringify(schedule.task_input, null, 2)}
                </pre>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Schedule Details */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5" />
                Schedule
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Cron</span>
                <code className="text-xs bg-muted px-2 py-1 rounded">
                  {schedule.cron_expression}
                </code>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Timezone</span>
                <span>{schedule.timezone}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Priority</span>
                <Badge variant="outline">{schedule.task_priority}</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Agent</span>
                <Link
                  href={PROTECTED_ROUTES.agentDetail(schedule.agent_id)}
                  className="text-primary hover:underline flex items-center gap-1"
                >
                  <Bot className="h-4 w-4" />
                  View
                </Link>
              </div>
            </CardContent>
          </Card>

          {/* Run Stats */}
          <Card>
            <CardHeader>
              <CardTitle>Statistics</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Total Runs</span>
                <span className="font-medium">{schedule.run_count}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Successful</span>
                <span className="font-medium text-green-600">{schedule.success_count}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Failed</span>
                <span className="font-medium text-destructive">{schedule.failure_count}</span>
              </div>
            </CardContent>
          </Card>

          {/* Timeline */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5" />
                Timeline
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {schedule.next_run_at && (
                <div>
                  <span className="text-sm text-muted-foreground">Next Run</span>
                  <p className="font-medium">{formatDateTime(schedule.next_run_at)}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatRelativeTime(schedule.next_run_at)}
                  </p>
                </div>
              )}
              {schedule.last_run_at && (
                <div>
                  <span className="text-sm text-muted-foreground">Last Run</span>
                  <p className="font-medium">{formatDateTime(schedule.last_run_at)}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatRelativeTime(schedule.last_run_at)}
                  </p>
                </div>
              )}
              <div>
                <span className="text-sm text-muted-foreground">Created</span>
                <p className="font-medium">{formatDateTime(schedule.created_at)}</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
