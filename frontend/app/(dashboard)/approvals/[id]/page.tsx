/**
 * Approval Detail Page
 */

"use client";

import { use, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/shared/page-header";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useApproval, useApproveRequest, useRejectRequest } from "@/features/approvals";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatDateTime, formatRelativeTime } from "@/lib/utils/format";
import {
  Check,
  X,
  Clock,
  Bot,
  FileText,
  AlertTriangle,
} from "lucide-react";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function ApprovalDetailPage({ params }: PageProps) {
  const { id } = use(params);
  const router = useRouter();
  const { data: approval, isLoading, error } = useApproval(id);
  const approveRequest = useApproveRequest();
  const rejectRequest = useRejectRequest();
  
  const [dialogType, setDialogType] = useState<"approve" | "reject" | null>(null);
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");

  if (isLoading) {
    return <PageLoading message="Loading approval..." />;
  }

  if (error || !approval) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <p className="text-muted-foreground">Approval not found</p>
        <Button variant="outline" className="mt-4" asChild>
          <Link href={PROTECTED_ROUTES.approvals}>Back to Approvals</Link>
        </Button>
      </div>
    );
  }

  const isPending = approval.status === "pending";

  const confirmApprove = () => {
    approveRequest.mutate(
      { id: approval.id, note: note || undefined },
      {
        onSuccess: () => {
          setDialogType(null);
          router.push(PROTECTED_ROUTES.approvals);
        },
      }
    );
  };

  const confirmReject = () => {
    if (reason) {
      rejectRequest.mutate(
        { id: approval.id, reason, note: note || undefined },
        {
          onSuccess: () => {
            setDialogType(null);
            router.push(PROTECTED_ROUTES.approvals);
          },
        }
      );
    }
  };

  return (
    <>
      <div className="flex flex-col gap-6">
        <PageHeader title={approval.title}>
          <div className="flex items-center gap-2">
            <StatusBadge status={approval.status} />
            {isPending && (
              <>
                <Button onClick={() => setDialogType("approve")}>
                  <Check className="mr-2 h-4 w-4" />
                  Approve
                </Button>
                <Button variant="destructive" onClick={() => setDialogType("reject")}>
                  <X className="mr-2 h-4 w-4" />
                  Reject
                </Button>
              </>
            )}
          </div>
        </PageHeader>

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Description */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FileText className="h-5 w-5" />
                  Request Details
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-muted-foreground whitespace-pre-wrap">
                  {approval.description || "No description provided"}
                </p>
              </CardContent>
            </Card>

            {/* Context */}
            {approval.context && (
              <Card>
                <CardHeader>
                  <CardTitle>Context</CardTitle>
                </CardHeader>
                <CardContent>
                  <pre className="text-sm whitespace-pre-wrap bg-muted p-4 rounded-lg overflow-auto max-h-[400px]">
                    {typeof approval.context === "string"
                      ? approval.context
                      : JSON.stringify(approval.context, null, 2)}
                  </pre>
                </CardContent>
              </Card>
            )}

            {/* Response (if not pending) */}
            {!isPending && (
              <Card className={approval.status === "rejected" ? "border-destructive" : "border-green-500"}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    {approval.status === "approved" ? (
                      <Check className="h-5 w-5 text-green-500" />
                    ) : (
                      <X className="h-5 w-5 text-destructive" />
                    )}
                    Response
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {approval.rejection_reason && (
                    <div>
                      <span className="text-sm text-muted-foreground">Reason</span>
                      <p className="mt-1">{approval.rejection_reason}</p>
                    </div>
                  )}
                  {approval.response_note && (
                    <div>
                      <span className="text-sm text-muted-foreground">Note</span>
                      <p className="mt-1">{approval.response_note}</p>
                    </div>
                  )}
                  {approval.resolved_at && (
                    <div>
                      <span className="text-sm text-muted-foreground">Resolved</span>
                      <p className="mt-1">{formatDateTime(approval.resolved_at)}</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Details */}
            <Card>
              <CardHeader>
                <CardTitle>Details</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Type</span>
                  <Badge variant="outline">{approval.approval_type}</Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">Urgency</span>
                  <Badge
                    variant={
                      approval.urgency === "critical" || approval.urgency === "high"
                        ? "destructive"
                        : "secondary"
                    }
                  >
                    {approval.urgency}
                  </Badge>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Agent</span>
                  <Link
                    href={PROTECTED_ROUTES.agentDetail(approval.agent_id)}
                    className="text-primary hover:underline flex items-center gap-1"
                  >
                    <Bot className="h-4 w-4" />
                    View
                  </Link>
                </div>
                {approval.task_id && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Task</span>
                    <Link
                      href={PROTECTED_ROUTES.taskDetail(approval.task_id)}
                      className="text-primary hover:underline"
                    >
                      View
                    </Link>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Expiration Warning */}
            {isPending && approval.expires_at && (
              <Card className="border-yellow-500 bg-yellow-50 dark:bg-yellow-950/20">
                <CardContent className="pt-6">
                  <div className="flex items-start gap-3">
                    <AlertTriangle className="h-5 w-5 text-yellow-600 mt-0.5" />
                    <div>
                      <p className="font-medium text-yellow-600">Expires Soon</p>
                      <p className="text-sm text-muted-foreground">
                        {formatRelativeTime(approval.expires_at)}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Timeline */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Clock className="h-5 w-5" />
                  Timeline
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <span className="text-sm text-muted-foreground">Created</span>
                  <p className="font-medium">{formatDateTime(approval.created_at)}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatRelativeTime(approval.created_at)}
                  </p>
                </div>
                {approval.expires_at && (
                  <div>
                    <span className="text-sm text-muted-foreground">Expires</span>
                    <p className="font-medium">{formatDateTime(approval.expires_at)}</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* Approve Dialog */}
      <Dialog open={dialogType === "approve"} onOpenChange={() => setDialogType(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Approve Request</DialogTitle>
            <DialogDescription>
              Confirm that you want to approve this request.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="approve-note">Note (optional)</Label>
              <Textarea
                id="approve-note"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Add a note for the approval..."
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogType(null)}>
              Cancel
            </Button>
            <Button onClick={confirmApprove} disabled={approveRequest.isPending}>
              {approveRequest.isPending ? "Approving..." : "Approve"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Reject Dialog */}
      <Dialog open={dialogType === "reject"} onOpenChange={() => setDialogType(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Reject Request</DialogTitle>
            <DialogDescription>
              Please provide a reason for rejecting this request.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="reject-reason">Reason *</Label>
              <Textarea
                id="reject-reason"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Why are you rejecting this request?"
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="reject-note">Additional Note (optional)</Label>
              <Textarea
                id="reject-note"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Any additional comments..."
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogType(null)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={confirmReject}
              disabled={!reason || rejectRequest.isPending}
            >
              {rejectRequest.isPending ? "Rejecting..." : "Reject"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
