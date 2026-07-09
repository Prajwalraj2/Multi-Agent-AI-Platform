/**
 * Schedules Hooks
 * 
 * React Query hooks for fetching and mutating schedule data.
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  listSchedules,
  getSchedule,
  createSchedule,
  updateSchedule,
  deleteSchedule,
  triggerSchedule,
  pauseSchedule,
  enableSchedule,
  disableSchedule,
  type ScheduleFilters,
  type ScheduleCreateInput,
  type ScheduleUpdateInput,
} from "../api/schedules";
import { getApiErrorMessage } from "@/lib/api";

/** Query key factory */
export const scheduleKeys = {
  all: ["schedules"] as const,
  lists: () => [...scheduleKeys.all, "list"] as const,
  list: (filters: ScheduleFilters) => [...scheduleKeys.lists(), filters] as const,
  details: () => [...scheduleKeys.all, "detail"] as const,
  detail: (id: string) => [...scheduleKeys.details(), id] as const,
};

/** Hook to fetch paginated schedules list */
export function useSchedules(filters: ScheduleFilters = {}) {
  return useQuery({
    queryKey: scheduleKeys.list(filters),
    queryFn: () => listSchedules(filters),
  });
}

/** Hook to fetch a single schedule */
export function useSchedule(id: string) {
  return useQuery({
    queryKey: scheduleKeys.detail(id),
    queryFn: () => getSchedule(id),
    enabled: !!id,
  });
}

/** Hook to create a new schedule */
export function useCreateSchedule() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: ScheduleCreateInput) => createSchedule(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: scheduleKeys.lists() });
      toast.success("Schedule created successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to update a schedule */
export function useUpdateSchedule() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ScheduleUpdateInput }) => 
      updateSchedule(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: scheduleKeys.lists() });
      queryClient.invalidateQueries({ queryKey: scheduleKeys.detail(id) });
      toast.success("Schedule updated successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to delete a schedule */
export function useDeleteSchedule() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (id: string) => deleteSchedule(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: scheduleKeys.lists() });
      toast.success("Schedule deleted successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to trigger a schedule manually */
export function useTriggerSchedule() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (id: string) => triggerSchedule(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: scheduleKeys.lists() });
      toast.success("Schedule triggered - task created");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to toggle schedule status */
export function useToggleSchedule() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, action }: { id: string; action: "enable" | "disable" | "pause" }) => {
      switch (action) {
        case "enable":
          return enableSchedule(id);
        case "disable":
          return disableSchedule(id);
        case "pause":
          return pauseSchedule(id);
      }
    },
    onSuccess: (_, { id, action }) => {
      queryClient.invalidateQueries({ queryKey: scheduleKeys.lists() });
      queryClient.invalidateQueries({ queryKey: scheduleKeys.detail(id) });
      toast.success(`Schedule ${action}d successfully`);
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}
