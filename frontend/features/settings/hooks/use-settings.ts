/**
 * Settings Hooks
 * 
 * React Query hooks for settings management.
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  updateProfile,
  changePassword,
  getOrganization,
  updateOrganization,
  listMembers,
  inviteMember,
  updateMemberRole,
  removeMember,
  type ProfileUpdateInput,
  type PasswordChangeInput,
  type OrganizationUpdateInput,
  type InviteMemberInput,
  type UpdateMemberRoleInput,
} from "../api/settings";
import { getApiErrorMessage } from "@/lib/api";
import { useAuthStore } from "@/stores/auth-store";

/** Query keys */
export const settingsKeys = {
  organization: (id: string) => ["organization", id] as const,
  members: (orgId: string) => ["members", orgId] as const,
};

/** Profile hooks */

export function useUpdateProfile() {
  const refreshUser = useAuthStore((state) => state.refreshUser);
  
  return useMutation({
    mutationFn: (data: ProfileUpdateInput) => updateProfile(data),
    onSuccess: () => {
      refreshUser();
      toast.success("Profile updated successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (data: PasswordChangeInput) => changePassword(data),
    onSuccess: () => {
      toast.success("Password changed successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Organization hooks */

export function useOrganization(id: string) {
  return useQuery({
    queryKey: settingsKeys.organization(id),
    queryFn: () => getOrganization(id),
    enabled: !!id,
  });
}

export function useUpdateOrganization() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: OrganizationUpdateInput }) =>
      updateOrganization(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: settingsKeys.organization(id) });
      toast.success("Organization updated successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

/** Team hooks */

export function useMembers(orgId: string, page = 1, pageSize = 20) {
  return useQuery({
    queryKey: [...settingsKeys.members(orgId), page],
    queryFn: () => listMembers(orgId, page, pageSize),
    enabled: !!orgId,
  });
}

export function useInviteMember() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ orgId, data }: { orgId: string; data: InviteMemberInput }) =>
      inviteMember(orgId, data),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: settingsKeys.members(orgId) });
      toast.success("Member invited successfully");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

export function useUpdateMemberRole() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({
      orgId,
      userId,
      data,
    }: {
      orgId: string;
      userId: string;
      data: UpdateMemberRoleInput;
    }) => updateMemberRole(orgId, userId, data),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: settingsKeys.members(orgId) });
      toast.success("Member role updated");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}

export function useRemoveMember() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ orgId, userId }: { orgId: string; userId: string }) =>
      removeMember(orgId, userId),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: settingsKeys.members(orgId) });
      toast.success("Member removed");
    },
    onError: (error) => {
      toast.error(getApiErrorMessage(error));
    },
  });
}
