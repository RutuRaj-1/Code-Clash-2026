const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export type TaskDisplayStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED" | "BLOCKED";

export interface PlannerTaskView {
  task_id: string;
  plan_id: string;
  step_number: number;
  task_kind: "prerequisite_service" | "document_prep" | "application_step";
  title: Record<string, string>;
  description: Record<string, string>;
  channel?: string | null;
  portal_url?: string | null;
  is_mandatory: boolean;
  prerequisite_task_ids: string[];
  status: TaskDisplayStatus;
  status_reason: string;
}

export interface StatusEvent {
  event_id: string;
  session_id: string;
  plan_id: string;
  status: string;
  provenance: "citizen_self_reported" | "system" | "official_verified";
  masked_reference_number?: string | null;
  recorded_at: string;
}

export interface ApplicationPlan {
  plan_id: string;
  session_id: string;
  scheme_id: string;
  scheme_version_id: string;
  revision: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface PlanBundleResponse {
  plan: ApplicationPlan;
  target_type: "scheme" | "service";
  target_id: string;
  target_title: Record<string, string>;
  is_discovery_only: boolean;
  tasks: PlannerTaskView[];
  ready_for_submission: boolean;
  readiness_blockers: string[];
  status_events: StatusEvent[];
  disclaimer: string;
}

export interface HelperShareSummary {
  target_title: string;
  scheme_version_id: string;
  checklist_items: Array<{ step: string; title: string; status: string }>;
  official_portal_urls: string[];
  disclaimer: string;
}

export async function fetchCurrentPlan(
  sessionId: string,
  guestToken: string
): Promise<PlanBundleResponse | null> {
  const resp = await fetch(
    `${API_BASE}/api/v1/plans/current?session_id=${encodeURIComponent(sessionId)}`,
    {
      headers: {
        Authorization: `Bearer ${guestToken}`,
        "X-Session-Id": sessionId,
      },
    }
  );
  if (resp.status === 404) return null;
  if (!resp.ok) throw new Error(`Failed to load plan (${resp.status})`);
  return (await resp.json()) as PlanBundleResponse;
}

export async function generatePlan(
  sessionId: string,
  guestToken: string,
  options: { targetType?: "scheme" | "service"; targetId?: string; regenerate?: boolean } = {}
): Promise<PlanBundleResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/plans/generate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      target_type: options.targetType ?? "scheme",
      target_id: options.targetId,
      regenerate: options.regenerate ?? false,
    }),
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Plan generation failed (${resp.status})`);
  }
  return (await resp.json()) as PlanBundleResponse;
}

export async function updatePlanTask(
  sessionId: string,
  guestToken: string,
  taskId: string,
  status: TaskDisplayStatus
): Promise<PlanBundleResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/plans/tasks/${encodeURIComponent(taskId)}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({ session_id: sessionId, status }),
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Task update failed (${resp.status})`);
  }
  return (await resp.json()) as PlanBundleResponse;
}

export async function recordFollowUpStatus(
  sessionId: string,
  guestToken: string,
  status: string,
  referenceNumber?: string
): Promise<PlanBundleResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/plans/follow-up`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      status,
      reference_number: referenceNumber || undefined,
    }),
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Failed to record status (${resp.status})`);
  }
  return (await resp.json()) as PlanBundleResponse;
}

export async function fetchHelperShareSummary(
  sessionId: string,
  guestToken: string
): Promise<HelperShareSummary> {
  const resp = await fetch(
    `${API_BASE}/api/v1/plans/share?session_id=${encodeURIComponent(sessionId)}`,
    {
      headers: {
        Authorization: `Bearer ${guestToken}`,
        "X-Session-Id": sessionId,
      },
    }
  );
  if (!resp.ok) throw new Error(`Share summary failed (${resp.status})`);
  return (await resp.json()) as HelperShareSummary;
}
