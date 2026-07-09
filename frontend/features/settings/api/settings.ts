/**
 * Settings API Functions
 * 
 * API calls for user profile, organization, and team management.
 */

import { apiClient } from "@/lib/api";
import type { User, Organization, Membership, PaginatedResponse } from "@/types";

/** Profile Management */

export interface ProfileUpdateInput {
  full_name?: string;
  bio?: string;
  avatar_url?: string;
}

export interface PasswordChangeInput {
  current_password: string;
  new_password: string;
}

export async function updateProfile(data: ProfileUpdateInput): Promise<User> {
  const response = await apiClient.put("/auth/me", data);
  return response.data;
}

export async function changePassword(data: PasswordChangeInput): Promise<void> {
  await apiClient.put("/auth/me/password", data);
}

/** Organization Management */

export interface OrganizationUpdateInput {
  name?: string;
  description?: string;
  logo_url?: string;
  settings?: Record<string, unknown>;
}

export async function getOrganization(id: string): Promise<Organization> {
  const response = await apiClient.get(`/organizations/${id}`);
  return response.data;
}

export async function updateOrganization(id: string, data: OrganizationUpdateInput): Promise<Organization> {
  const response = await apiClient.put(`/organizations/${id}`, data);
  return response.data;
}

/** Team Management */

export interface InviteMemberInput {
  email: string;
  role: string;
}

export interface UpdateMemberRoleInput {
  role: string;
}

export async function listMembers(
  orgId: string,
  page = 1,
  pageSize = 20
): Promise<PaginatedResponse<Membership>> {
  const response = await apiClient.get(
    `/organizations/${orgId}/members?page=${page}&page_size=${pageSize}`
  );
  return response.data;
}

export async function inviteMember(orgId: string, data: InviteMemberInput): Promise<Membership> {
  const response = await apiClient.post(`/organizations/${orgId}/members`, data);
  return response.data;
}

export async function updateMemberRole(
  orgId: string,
  userId: string,
  data: UpdateMemberRoleInput
): Promise<Membership> {
  const response = await apiClient.put(`/organizations/${orgId}/members/${userId}`, data);
  return response.data;
}

export async function removeMember(orgId: string, userId: string): Promise<void> {
  await apiClient.delete(`/organizations/${orgId}/members/${userId}`);
}

export async function leaveOrganization(orgId: string): Promise<void> {
  await apiClient.post(`/organizations/${orgId}/leave`);
}

export async function transferOwnership(orgId: string, newOwnerId: string): Promise<void> {
  await apiClient.post(`/organizations/${orgId}/transfer-ownership?new_owner_id=${newOwnerId}`);
}
