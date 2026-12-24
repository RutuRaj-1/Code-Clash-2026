import type { SupportedLocale } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface InferredFactCandidate {
  fact_key: string;
  value: unknown;
  confidence: "low" | "medium" | "high";
  explicit_confirmation: false;
}

export interface ExtractedIntent {
  classification: "SCHEME_DISCOVERY" | "SERVICE_DISCOVERY" | "COMBINED_NEED" | "UNCLEAR";
  sectors: string[];
  jurisdiction_state?: string | null;
  beneficiary_types: string[];
  keywords: string[];
  potential_facts: InferredFactCandidate[];
  missing_information: string[];
  clarifying_question?: string | null;
  provider_used: "sarvam" | "gemini" | "deterministic_fallback";
  provider_error?: string | null;
}

export interface DiscoveryMatch {
  record_type: "scheme" | "service";
  record_id: string;
  canonical_slug: string;
  title: Record<string, string>;
  summary: Record<string, string>;
  sector_or_category: string;
  jurisdiction_state: string;
  lifecycle_status: string;
  verification_status: string;
  source_ids: string[];
  official_urls: string[];
  relevance_score: number;
  relevance_reasons: string[];
  related_service_ids: string[];
}

export interface UnifiedDiscoveryResponse {
  status: "MATCHES_FOUND" | "NEEDS_CLARIFICATION" | "NO_MATCH" | "EMPTY_CATALOGUE";
  intent: ExtractedIntent;
  schemes: DiscoveryMatch[];
  services: DiscoveryMatch[];
  clarification_prompt?: string | null;
  notice: string;
}

export async function queryUnifiedDiscovery(
  sessionId: string,
  guestToken: string,
  query: string,
  locale: SupportedLocale
): Promise<UnifiedDiscoveryResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/discovery/query`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      query,
      locale,
      limit: 8,
    }),
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Discovery request failed (${resp.status})`);
  }
  return (await resp.json()) as UnifiedDiscoveryResponse;
}
