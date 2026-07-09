/**
 * Approval List Component
 * 
 * Displays pending and resolved approval requests.
 */

"use client";

import { useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { EmptyState } from "@/components/shared/empty-state";
import { PageLoading } from "@/components/shared/loading-spinner";
import { StatusBadge } from "@/components/shared/status-badge";
import { useApprovals, useApproveRequest, useRejectRequest } from "../hooks/use-approvals";
import { PROTECTED_ROUTES } from "@/config/routes";
import { formatRelativeTime } from "@/lib/utils/format";
import type { ApprovalFilters } from "../api/approvals";
import { ClipboardCheck, Check, X } from "lucide-react";

interface ApprovalListProps {
  initialFilters?: ApprovalFilters;
}

export function ApprovalList({ initialFilters = {} }: ApprovalListProps) {
  const [filters, setFilters] = useState<ApprovalFilters>({
    page: 1,
    page_size: 20,
    ...initialFilters,
  });
  
  const { data, isLoading, error } = useApprovals(filters);
  const approveRequest = useApproveRequest();
  const rejectRequest = useRejectRequest();
  
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [dialogType, setDialogType] = useState<"approve" | "reject" | null>(null);
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");

  if (isLoading) {
    return <PageLoading message="Loading approvals..." />;
  }

  if (error) {
    return (
      <EmptyState
        icon={ClipboardCheck}
        title="Failed to load approvals"
        description="There was an error loading approvals. Please try again."
        action={{
          label: "Retry",
          onClick: () => window.location.reload(),
        }}
      />
    );
  }

  const approvals = data?.items || [];

  const handleApprove = (id: string) => {
    setSelectedId(id);
    setDialogType("approve");
    setNote("");
  };

  const handleReject = (id: string) => {
    setSelectedId(id);
    setDialogType("reject");
    setNote("");
    setReason("");
  };

  const confirmApprove = () => {
    if (selectedId) {
      approveRequest.mutate({ id: selectedId, note: note || undefined });
      setDialogType(null);
      setSelectedId(null);
    }
  };

  const confirmReject = () => {
    if (selectedId && reason) {
      rejectRequest.mutate({ id: selectedId, reason, note: note || undefined });
      setDialogType(null);
      setSelectedId(null);
    }
  };

  const getUrgencyColor = (urgency: string) => {
    switch (urgency) {
      case "critical":
        return "destructive";
      case "high":
        return "destructive";
      case "medium":
        return "secondary";
      default:
        return "outline";
    }
  };

  return (
    <>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Approval Requests</CardTitle>
          <div className="flex items-center gap-2">
          <Select
            value={filters.status || "all"}
            onValueChange={(value) =>
              value && setFilters({ ...filters, status: value === "all" ? undefined : value })
            }
          >
              <SelectTrigger className="w-[130px]">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All</SelectItem>
                <SelectItem value="pending">Pending</SelectItem>
                <SelectItem value="approved">Approved</SelectItem>
                <SelectItem value="rejected">Rejected</SelectItem>
                <SelectItem value="expired">Expired</SelectItem>
              </SelectContent>
            </Select>
          <Select
            value={filters.urgency || "all"}
            onValueChange={(value) =>
              value && setFilters({ ...filters, urgency: value === "all" ? undefined : value })
            }
          >
              <SelectTrigger className="w-[130px]">
                <SelectValue placeholder="Urgency" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All</SelectItem>
                <SelectItem value="low">Low</SelectItem>
                <SelectItem value="medium">Medium</SelectItem>
                <SelectItem value="high">High</SelectItem>
                <SelectItem value="critical">Critical</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {approvals.length === 0 ? (
            <EmptyState
              icon={ClipboardCheck}
              title="No approvals found"
              description="No approval requests match your filters."
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Request</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Urgency</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {approvals.map((approval) => (
                  <TableRow key={approval.id}>
                    <TableCell>
                      <Link
                        href={PROTECTED_ROUTES.approvalDetail(approval.id)}
                        className="font-medium hover:underline"
                      >
                        {approval.title}
                      </Link>
                      <p className="text-xs text-muted-foreground line-clamp-1">
                        {approval.description}
                      </p>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline">{approval.approval_type}</Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant={getUrgencyColor(approval.urgency) as "destructive" | "secondary" | "outline"}>
                        {approval.urgency}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={approval.status} />
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatRelativeTime(approval.created_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      {approval.status === "pending" && (
                        <div className="flex justify-end gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleApprove(approval.id)}
                          >
                            <Check className="h-4 w-4" />
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleReject(approval.id)}
                          >
                            <X className="h-4 w-4" />
                          </Button>
                        </div>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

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
