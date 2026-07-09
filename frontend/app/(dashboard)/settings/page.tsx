/**
 * Settings Page - Profile
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { ProfileForm, PasswordForm } from "@/features/settings";

export const metadata: Metadata = {
  title: "Profile Settings | MACP",
  description: "Manage your profile settings",
};

export default function SettingsPage() {
  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <PageHeader
        title="Profile Settings"
        description="Manage your account and security settings"
      />

      <ProfileForm />
      <PasswordForm />
    </div>
  );
}
