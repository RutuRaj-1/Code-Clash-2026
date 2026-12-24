import type { RuleEvaluationTrace, SchemeEligibilityResult } from "./eligibility";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface SourceEvidenceSummary {
  source_id: string;
  authority: string;
  official_url?: string | null;
  verification_status: string;
  retrieved_at?: string | null;
}

export interface LinkedServiceSummary {
  service_id: string;
  canonical_slug: string;
  title: Record<string, string>;
  service_category: string;
  lifecycle_status: string;
}

export type ShortlistGroup =
  | "POTENTIALLY_ELIGIBLE"
  | "MORE_INFORMATION_REQUIRED"
  | "CRITERIA_NOT_MET"
  | "DISCOVERY_ONLY";

export interface ShortlistItem {
  scheme_id: string;
  scheme_version_id: string;
  title: Record<string, string>;
  sector: string;
  lifecycle_status: string;
  group: ShortlistGroup;
  completeness_score: number;
  is_discovery_only: boolean;
  satisfied_rules: RuleEvaluationTrace[];
  unmet_rules: RuleEvaluationTrace[];
  unknown_rules: RuleEvaluationTrace[];
  linked_service_ids: string[];
  explanation_summary: string;
}

export interface ShortlistResponse {
  session_id: string;
  selected_scheme_id?: string | null;
  selected_scheme_version_id?: string | null;
  groups: Record<ShortlistGroup, ShortlistItem[]>;
  total_schemes: number;
  disclaimer: string;
}

export interface SchemeDetailResponse {
  scheme_id: string;
  canonical_slug: string;
  sector: string;
  title: Record<string, string>;
  short_description: Record<string, string>;
  jurisdiction: Record<string, unknown>;
  beneficiaries: string[];
  benefit?: Record<string, unknown> | null;
  application_channels: string[];
  application_steps: Array<Record<string, unknown>>;
  required_doc_group_ids: string[];
  linked_services: LinkedServiceSummary[];
  sources: SourceEvidenceSummary[];
  active_version_id: string;
  active_version_number?: number | null;
  last_reviewed_at?: string | null;
  lifecycle_status: string;
  is_discovery_only: boolean;
  eligibility?: SchemeEligibilityResult | null;
  disclaimer: string;
}

export interface ServiceDetailResponse {
  service_id: string;
  canonical_slug: string;
  service_category: string;
  department: string;
  title: Record<string, string>;
  purpose: Record<string, string>;
  requirements: string[];
  fees?: Record<string, unknown> | null;
  processing_time?: Record<string, unknown> | null;
  official_channels: string[];
  application_steps: Array<Record<string, unknown>>;
  sources: SourceEvidenceSummary[];
  active_version_id: string;
  lifecycle_status: string;
  disclaimer: string;
}

export async function fetchSchemeDetail(
  schemeId: string,
  sessionId?: string | null,
  guestToken?: string | null
): Promise<SchemeDetailResponse> {
  const headers: Record<string, string> = {};
  if (sessionId && guestToken) {
    headers["Authorization"] = `Bearer ${guestToken}`;
    headers["X-Session-Id"] = sessionId;
  }
  const resp = await fetch(`${API_BASE}/api/v1/catalogue/schemes/${encodeURIComponent(schemeId)}`, {
    headers,
  });
  if (!resp.ok) {
    throw new Error(`Scheme not available (${resp.status})`);
  }
  return (await resp.json()) as SchemeDetailResponse;
}

export async function fetchServiceDetail(serviceId: string): Promise<ServiceDetailResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/catalogue/services/${encodeURIComponent(serviceId)}`);
  if (!resp.ok) {
    throw new Error(`Service not available (${resp.status})`);
  }
  return (await resp.json()) as ServiceDetailResponse;
}

export async function selectSchemeInSession(
  sessionId: string,
  guestToken: string,
  schemeId: string
): Promise<SchemeDetailResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/shortlist/select`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({ session_id: sessionId, scheme_id: schemeId }),
  });
  if (!resp.ok) {
    throw new Error(`Failed to select scheme (${resp.status})`);
  }
  return (await resp.json()) as SchemeDetailResponse;
}

export async function compareSchemes(
  sessionId: string,
  guestToken: string,
  schemeIds: string[]
): Promise<SchemeDetailResponse[]> {
  const resp = await fetch(`${API_BASE}/api/v1/shortlist/compare`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({ session_id: sessionId, scheme_ids: schemeIds.slice(0, 3) }),
  });
  if (!resp.ok) {
    throw new Error(`Comparison failed (${resp.status})`);
  }
  return (await resp.json()) as SchemeDetailResponse[];
}
