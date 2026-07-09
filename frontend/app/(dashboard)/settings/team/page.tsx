/**
 * Settings Page - Team Management
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { TeamList } from "@/features/settings";

export const metadata: Metadata = {
  title: "Team Settings | MACP",
  description: "Manage your team members",
};

export default function TeamSettingsPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Team Management"
        description="Invite and manage team members"
      />

      <TeamList />
    </div>
  );
}
