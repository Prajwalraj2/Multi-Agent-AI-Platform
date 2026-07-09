/**
 * Tasks Hooks
 * 
 * React Query hooks for fetching and mutating task data.
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  listTasks,
  getTask,
  createTask,
  updateTask,
  executeTask,
  cancelTask,
  retryTask,
  getTaskLogs,
  getTaskStats,
  type TaskFilters,
  type TaskCreateInput,
  type TaskUpdateInput,
} from "../api/tasks";
import { getApiErrorMessage } from "@/lib/api";

/** Query key factory */
export const taskKeys = {
  all: ["tasks"] as const,
  lists: () => [...taskKeys.all, "list"] as const,
  list: (filters: TaskFilters) => [...taskKeys.lists(), filters] as const,
  details: () => [...taskKeys.all, "detail"] as const,
  detail: (id: string) => [...taskKeys.details(), id] as const,
  logs: (id: string) => [...taskKeys.all, "logs", id] as const,
  stats: (agentId?: string) => [...taskKeys.all, "stats", agentId] as const,
};

/** Hook to fetch paginated tasks list */
export function useTasks(filters: TaskFilters = {}) {
  return useQuery({
    queryKey: taskKeys.list(filters),
    queryFn: () => listTasks(filters),
  });
}

/** Hook to fetch a single task */
export function useTask(id: string) {
  return useQuery({
    queryKey: taskKeys.detail(id),
    queryFn: () => getTask(id),
    enabled: !!id,
    refetchInterval: (query) => {
      const task = query.state.data;
      if (task && ["running", "queued"].includes(task.status)) {
        return 5000;
      }
      return false;
    },
  });
}

/** Hook to fetch task logs */
export function useTaskLogs(id: string, page = 1, pageSize = 100) {
  return useQuery({
    queryKey: taskKeys.logs(id),
    queryFn: () => getTaskLogs(id, page, pageSize),
    enabled: !!id,
  });
}

/** Hook to fetch task statistics */
export function useTaskStats(agentId?: string) {
  return useQuery({
    queryKey: taskKeys.stats(agentId),
    queryFn: () => getTaskStats(agentId),
  });
}

/** Hook to create a new task */
export function useCreateTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: TaskCreateInput) => createTask(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      toast.success("Task created successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to update a task */
export function useUpdateTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: TaskUpdateInput }) => 
      updateTask(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      queryClient.invalidateQueries({ queryKey: taskKeys.detail(id) });
      toast.success("Task updated successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to execute a task */
export function useExecuteTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (id: string) => executeTask(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      queryClient.invalidateQueries({ queryKey: taskKeys.detail(id) });
      toast.success("Task execution started");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to cancel a task */
export function useCancelTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) => 
      cancelTask(id, reason),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      queryClient.invalidateQueries({ queryKey: taskKeys.detail(id) });
      toast.success("Task cancelled");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Hook to retry a task */
export function useRetryTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (id: string) => retryTask(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      queryClient.invalidateQueries({ queryKey: taskKeys.detail(id) });
      toast.success("Task retry started");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}
