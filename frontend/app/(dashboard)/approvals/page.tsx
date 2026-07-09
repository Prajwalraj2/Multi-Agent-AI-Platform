/**
 * Approvals List Page
 */

import { type Metadata } from "next";
import { PageHeader } from "@/components/shared/page-header";
import { ApprovalList } from "@/features/approvals";

export const metadata: Metadata = {
  title: "Approvals | MACP",
  description: "Review and manage approval requests",
};

export default function ApprovalsPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Approvals"
        description="Review and respond to human-in-the-loop approval requests"
      />

      <ApprovalList />
    </div>
  );
}
