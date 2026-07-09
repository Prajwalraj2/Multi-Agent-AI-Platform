/**
 * Tasks List Page
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { TaskList } from "@/features/tasks";

export const metadata: Metadata = {
  title: "Tasks | MACP",
  description: "View and manage agent tasks",
};

export default function TasksPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Tasks"
        description="View and manage all agent tasks"
      />

      <TaskList />
    </div>
  );
}
