/**
 * Create Schedule Page
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { ScheduleForm } from "@/features/schedules";

export const metadata: Metadata = {
  title: "Create Schedule | MACP",
  description: "Create a new automated schedule",
};

export default function NewSchedulePage() {
  return (
    <div className="flex flex-col gap-6 max-w-3xl">
      <PageHeader
        title="Create Schedule"
        description="Configure a new automated schedule"
      />
      
      <ScheduleForm />
    </div>
  );
}
