const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface RuleEvaluationTrace {
  rule_id: string;
  operator: string;
  verdict: "PASS" | "FAIL" | "UNKNOWN";
  fact_key?: string | null;
  expected?: unknown;
  observed?: unknown;
  evidence_source_version_id?: string | null;
  explanation: string;
}

export interface SchemeEligibilityResult {
  scheme_id: string;
  scheme_version_id: string;
  title: Record<string, string>;
  lifecycle_status: string;
  verdict: "PASS" | "FAIL" | "UNKNOWN";
  is_discovery_only: boolean;
  satisfied_rules: RuleEvaluationTrace[];
  unmet_rules: RuleEvaluationTrace[];
  unknown_rules: RuleEvaluationTrace[];
  disclaimer: string;
}

export interface AdaptiveQuestion {
  fact_key: string;
  input_type: "multiple_choice" | "boolean" | "numeric" | "date" | "text";
  prompt: Record<string, string>;
  help_text: Record<string, string>;
  options: Array<{ value: string; label: Record<string, string> }>;
  high_impact_confirmation: boolean;
  used_by_scheme_ids: string[];
}

export interface ConfirmedFact {
  fact_id: string;
  session_id: string;
  fact_key: string;
  value: unknown;
  value_type: string;
  provenance: string;
  explicit_confirmation: boolean;
  confirmed_at: string;
}

export interface EligibilitySummaryResponse {
  session_id: string;
  eligible: SchemeEligibilityResult[];
  needs_info: SchemeEligibilityResult[];
  unmet: SchemeEligibilityResult[];
  discovery_only: SchemeEligibilityResult[];
  next_questions: AdaptiveQuestion[];
  confirmed_facts: ConfirmedFact[];
  skipped_fact_keys: string[];
  disclaimer: string;
}

export async function fetchQuestionnaire(
  sessionId: string,
  guestToken: string
): Promise<EligibilitySummaryResponse> {
  const resp = await fetch(
    `${API_BASE}/api/v1/eligibility/questionnaire?session_id=${encodeURIComponent(sessionId)}`,
    {
      headers: {
        Authorization: `Bearer ${guestToken}`,
        "X-Session-Id": sessionId,
      },
    }
  );
  if (!resp.ok) {
    throw new Error(`Failed to load eligibility questionnaire (${resp.status})`);
  }
  return (await resp.json()) as EligibilitySummaryResponse;
}

export async function confirmCitizenFact(
  sessionId: string,
  guestToken: string,
  payload: {
    fact_key: string;
    value: unknown;
    value_type: "string" | "number" | "boolean" | "date" | "list";
    provenance: "user_text" | "user_mcq" | "user_voice_confirmed" | "ocr_confirmed";
  }
): Promise<EligibilitySummaryResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/eligibility/facts`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      ...payload,
      explicit_confirmation: true,
    }),
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Failed to confirm fact (${resp.status})`);
  }
  return (await resp.json()) as EligibilitySummaryResponse;
}

export async function skipCitizenFact(
  sessionId: string,
  guestToken: string,
  factKey: string
): Promise<EligibilitySummaryResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/eligibility/skip`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({ session_id: sessionId, fact_key: factKey }),
  });
  if (!resp.ok) {
    throw new Error(`Failed to skip question (${resp.status})`);
  }
  return (await resp.json()) as EligibilitySummaryResponse;
}
