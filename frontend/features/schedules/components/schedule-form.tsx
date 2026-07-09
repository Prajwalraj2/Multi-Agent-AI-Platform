/**
 * Schedule Form Component
 * 
 * Form for creating or editing a schedule with validation.
 */

"use client";

import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { useCreateSchedule, useUpdateSchedule } from "../hooks/use-schedules";
import { useAgents } from "@/features/agents";
import { PROTECTED_ROUTES } from "@/config/routes";
import type { Schedule } from "@/types/api";
import { Loader2, Info } from "lucide-react";

const scheduleSchema = z.object({
  name: z.string().min(1, "Name is required").max(100),
  description: z.string().max(500).optional(),
  cron_expression: z.string().min(1, "Cron expression is required"),
  timezone: z.string(),
  agent_id: z.string().min(1, "Agent is required"),
  task_title_template: z.string().optional(),
  task_description: z.string().optional(),
  task_priority: z.string(),
});

type ScheduleFormData = z.infer<typeof scheduleSchema>;

interface ScheduleFormProps {
  schedule?: Schedule;
  isEditing?: boolean;
}

const timezones = [
  { value: "UTC", label: "UTC" },
  { value: "America/New_York", label: "Eastern Time (ET)" },
  { value: "America/Chicago", label: "Central Time (CT)" },
  { value: "America/Denver", label: "Mountain Time (MT)" },
  { value: "America/Los_Angeles", label: "Pacific Time (PT)" },
  { value: "Europe/London", label: "London (GMT)" },
  { value: "Europe/Paris", label: "Paris (CET)" },
  { value: "Asia/Tokyo", label: "Tokyo (JST)" },
  { value: "Asia/Kolkata", label: "India (IST)" },
];

const priorities = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "critical", label: "Critical" },
];

const cronExamples = [
  { expression: "0 9 * * 1-5", description: "Weekdays at 9 AM" },
  { expression: "0 0 * * *", description: "Daily at midnight" },
  { expression: "0 */6 * * *", description: "Every 6 hours" },
  { expression: "0 9 * * 1", description: "Every Monday at 9 AM" },
  { expression: "0 0 1 * *", description: "First of every month" },
];

export function ScheduleForm({ schedule, isEditing = false }: ScheduleFormProps) {
  const router = useRouter();
  const createSchedule = useCreateSchedule();
  const updateSchedule = useUpdateSchedule();
  const { data: agentsData, isLoading: agentsLoading } = useAgents({ page_size: 100 });

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<ScheduleFormData>({
    resolver: zodResolver(scheduleSchema),
    defaultValues: {
      name: schedule?.name || "",
      description: schedule?.description || "",
      cron_expression: schedule?.cron_expression || "",
      timezone: schedule?.timezone || "UTC",
      agent_id: schedule?.agent_id || "",
      task_title_template: schedule?.task_title_template || "",
      task_description: schedule?.task_description || "",
      task_priority: schedule?.task_priority || "medium",
    },
  });

  const onSubmit = async (data: ScheduleFormData) => {
    try {
      if (isEditing && schedule) {
        await updateSchedule.mutateAsync({ id: schedule.id, data });
        router.push(PROTECTED_ROUTES.scheduleDetail(schedule.id));
      } else {
        const newSchedule = await createSchedule.mutateAsync(data);
        router.push(PROTECTED_ROUTES.scheduleDetail(newSchedule.id));
      }
    } catch {
      // Error handled by mutation
    }
  };

  const isPending = createSchedule.isPending || updateSchedule.isPending;
  const agents = agentsData?.items || [];

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Schedule Details</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="name">Name *</Label>
            <Input
              id="name"
              placeholder="e.g., Daily Report Generation"
              {...register("name")}
            />
            {errors.name && (
              <p className="text-sm text-destructive">{errors.name.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="What does this schedule do?"
              rows={2}
              {...register("description")}
            />
          </div>

          <div className="space-y-2">
            <Label>Agent *</Label>
            {agentsLoading ? (
              <p className="text-sm text-muted-foreground">Loading agents...</p>
            ) : (
              <Select
                value={watch("agent_id")}
                onValueChange={(value) => value && setValue("agent_id", value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select an agent" />
                </SelectTrigger>
                <SelectContent>
                  {agents.map((agent) => (
                    <SelectItem key={agent.id} value={agent.id}>
                      {agent.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
            {errors.agent_id && (
              <p className="text-sm text-destructive">{errors.agent_id.message}</p>
            )}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Schedule Timing</CardTitle>
          <CardDescription>Configure when this schedule runs using cron syntax</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="cron_expression">Cron Expression *</Label>
            <Input
              id="cron_expression"
              placeholder="e.g., 0 9 * * 1-5"
              {...register("cron_expression")}
            />
            {errors.cron_expression && (
              <p className="text-sm text-destructive">{errors.cron_expression.message}</p>
            )}
            
            <div className="flex items-start gap-2 p-3 bg-muted rounded-lg text-sm">
              <Info className="h-4 w-4 mt-0.5 text-muted-foreground" />
              <div>
                <p className="font-medium">Common Examples:</p>
                <ul className="mt-1 space-y-1 text-muted-foreground">
                  {cronExamples.map((ex) => (
                    <li key={ex.expression}>
                      <code className="bg-background px-1 rounded">{ex.expression}</code> - {ex.description}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          <div className="space-y-2">
            <Label>Timezone</Label>
            <Select
              value={watch("timezone")}
              onValueChange={(value) => value && setValue("timezone", value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select timezone" />
              </SelectTrigger>
              <SelectContent>
                {timezones.map((tz) => (
                  <SelectItem key={tz.value} value={tz.value}>
                    {tz.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Task Configuration</CardTitle>
          <CardDescription>Configure the task that will be created when this schedule runs</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="task_title_template">Task Title Template</Label>
            <Input
              id="task_title_template"
              placeholder="e.g., Daily Report - {date}"
              {...register("task_title_template")}
            />
            <p className="text-xs text-muted-foreground">
              Use {"{date}"} to include the run date
            </p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="task_description">Task Description</Label>
            <Textarea
              id="task_description"
              placeholder="Description for created tasks..."
              rows={2}
              {...register("task_description")}
            />
          </div>

          <div className="space-y-2">
            <Label>Task Priority</Label>
            <Select
              value={watch("task_priority")}
              onValueChange={(value) => value && setValue("task_priority", value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select priority" />
              </SelectTrigger>
              <SelectContent>
                {priorities.map((p) => (
                  <SelectItem key={p.value} value={p.value}>
                    {p.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      <div className="flex justify-end gap-4">
        <Button
          type="button"
          variant="outline"
          onClick={() => router.back()}
        >
          Cancel
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              {isEditing ? "Saving..." : "Creating..."}
            </>
          ) : (
            isEditing ? "Save Changes" : "Create Schedule"
          )}
        </Button>
      </div>
    </form>
  );
}
