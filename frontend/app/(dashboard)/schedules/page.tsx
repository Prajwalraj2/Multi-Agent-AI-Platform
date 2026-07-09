/**
 * Schedules List Page
 */

import { type Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/shared/page-header";
import { ScheduleList } from "@/features/schedules";
import { Button } from "@/components/ui/button";
import { PROTECTED_ROUTES } from "@/config/routes";
import { Plus } from "lucide-react";

export const metadata: Metadata = {
  title: "Schedules | MACP",
  description: "Manage automated schedules",
};

export default function SchedulesPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Schedules"
        description="Automate recurring tasks with schedules"
      >
        <Button asChild>
          <Link href={PROTECTED_ROUTES.scheduleNew}>
            <Plus className="mr-2 h-4 w-4" />
            New Schedule
          </Link>
        </Button>
      </PageHeader>

      <ScheduleList />
    </div>
  );
}
