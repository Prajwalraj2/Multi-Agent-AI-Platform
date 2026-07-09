/**
 * Schedule List Component
 * 
 * Displays schedules in a table format with status and actions.
 */

"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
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
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { EmptyState } from "@/components/shared/empty-state";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useSchedules, useTriggerSchedule, useToggleSchedule, useDeleteSchedule } from "../hooks/use-schedules";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatDateTime, formatRelativeTime } from "@/lib/utils/format";
import type { ScheduleFilters } from "../api/schedules";
import {
  Calendar,
  MoreVertical,
  Play,
  Pause,
  Power,
  PowerOff,
  Trash2,
  Settings,
  Clock,
} from "lucide-react";

interface ScheduleListProps {
  initialFilters?: ScheduleFilters;
}

export function ScheduleList({ initialFilters = {} }: ScheduleListProps) {
  const router = useRouter();
  const [filters] = useState<ScheduleFilters>({
    page: 1,
    page_size: 20,
    ...initialFilters,
  });
  
  const { data, isLoading, error } = useSchedules(filters);
  const triggerSchedule = useTriggerSchedule();
  const toggleSchedule = useToggleSchedule();
  const deleteSchedule = useDeleteSchedule();
  
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  if (isLoading) {
    return <PageLoading message="Loading schedules..." />;
  }

  if (error) {
    return (
      <EmptyState
        icon={Calendar}
        title="Failed to load schedules"
        description="There was an error loading schedules. Please try again."
        action={{
          label: "Retry",
          onClick: () => window.location.reload(),
        }}
      />
    );
  }

  const schedules = data?.items || [];

  if (schedules.length === 0) {
    return (
      <EmptyState
        icon={Calendar}
        title="No schedules yet"
        description="Create a schedule to automate recurring tasks."
        action={{
          label: "Create Schedule",
          onClick: () => router.push(PROTECTED_ROUTES.scheduleNew),
        }}
      />
    );
  }

  const handleDeleteClick = (id: string) => {
    setSelectedId(id);
    setDeleteDialogOpen(true);
  };

  const handleDeleteConfirm = () => {
    if (selectedId) {
      deleteSchedule.mutate(selectedId);
      setDeleteDialogOpen(false);
      setSelectedId(null);
    }
  };

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>Schedules</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Cron</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Next Run</TableHead>
                <TableHead>Last Run</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {schedules.map((schedule) => (
                <TableRow key={schedule.id}>
                  <TableCell>
                    <Link
                      href={PROTECTED_ROUTES.scheduleDetail(schedule.id)}
                      className="font-medium hover:underline"
                    >
                      {schedule.name}
                    </Link>
                    <p className="text-xs text-muted-foreground line-clamp-1">
                      {schedule.description}
                    </p>
                  </TableCell>
                  <TableCell>
                    <code className="text-xs bg-muted px-2 py-1 rounded">
                      {schedule.cron_expression}
                    </code>
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={schedule.is_enabled ? "active" : "disabled"} />
                  </TableCell>
                  <TableCell>
                    {schedule.next_run_at ? (
                      <div className="flex items-center gap-1 text-sm">
                        <Clock className="h-3 w-3" />
                        {formatRelativeTime(schedule.next_run_at)}
                      </div>
                    ) : (
                      "-"
                    )}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {schedule.last_run_at
                      ? formatRelativeTime(schedule.last_run_at)
                      : "Never"}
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
                          <Link href={PROTECTED_ROUTES.scheduleDetail(schedule.id)}>
                            <Settings className="mr-2 h-4 w-4" />
                            View Details
                          </Link>
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={() => triggerSchedule.mutate(schedule.id)}
                        >
                          <Play className="mr-2 h-4 w-4" />
                          Trigger Now
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        {schedule.is_enabled ? (
                          <>
                            <DropdownMenuItem
                              onClick={() =>
                                toggleSchedule.mutate({ id: schedule.id, action: "pause" })
                              }
                            >
                              <Pause className="mr-2 h-4 w-4" />
                              Pause
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() =>
                                toggleSchedule.mutate({ id: schedule.id, action: "disable" })
                              }
                            >
                              <PowerOff className="mr-2 h-4 w-4" />
                              Disable
                            </DropdownMenuItem>
                          </>
                        ) : (
                          <DropdownMenuItem
                            onClick={() =>
                              toggleSchedule.mutate({ id: schedule.id, action: "enable" })
                            }
                          >
                            <Power className="mr-2 h-4 w-4" />
                            Enable
                          </DropdownMenuItem>
                        )}
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          onClick={() => handleDeleteClick(schedule.id)}
                          className="text-destructive"
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          Delete
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Schedule</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this schedule? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteConfirm}
              disabled={deleteSchedule.isPending}
            >
              {deleteSchedule.isPending ? "Deleting..." : "Delete Schedule"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
