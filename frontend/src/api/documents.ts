import type { EligibilitySummaryResponse } from "./eligibility";
import type { SupportedLocale } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface ExtractedItem {
  label: string;
  value: string;
  confidence: "low" | "medium" | "high";
  verified_against_catalogue: false;
}

export interface CandidateDocumentFact {
  fact_key: string;
  value: unknown;
  value_type: "string" | "number" | "boolean" | "date" | "list";
  confidence: "low" | "medium" | "high";
  explicit_confirmation: false;
}

export interface DocumentAnalysisResponse {
  check_id: string;
  document_type: string;
  readability: "clear" | "partial" | "unreadable";
  recapture_guidance?: string | null;
  summary_explanation: string;
  relevant_text_excerpt: string;
  scheme_or_service_mentions: string[];
  extracted_dates: ExtractedItem[];
  extracted_requirements: ExtractedItem[];
  candidate_facts: CandidateDocumentFact[];
  provider_used: "gemini" | "pypdf_fallback" | "unconfigured_fallback";
  provider_error?: string | null;
  notice: string;
}

export async function compressImageIfNeeded(file: File): Promise<File> {
  if (!file.type.startsWith("image/") || file.size <= 350_000) {
    return file;
  }
  if (typeof createImageBitmap !== "function" || typeof document === "undefined") {
    return file;
  }
  try {
    const bitmap = await createImageBitmap(file);
    const maxDim = 1400;
    const scale = Math.min(1, maxDim / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", 0.8)
    );
    if (!blob || blob.size >= file.size) return file;
    return new File([blob], file.name.replace(/\.[^.]+$/, ".jpg"), {
      type: "image/jpeg",
    });
  } catch {
    return file;
  }
}

export async function analyzeDocumentUpload(
  sessionId: string,
  guestToken: string,
  file: File,
  locale: SupportedLocale
): Promise<DocumentAnalysisResponse> {
  const prepared = await compressImageIfNeeded(file);
  const form = new FormData();
  form.append("file", prepared);
  form.append("session_id", sessionId);
  form.append("locale", locale);

  const resp = await fetch(`${API_BASE}/api/v1/documents/analyze`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: form,
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Document analysis failed (${resp.status})`);
  }
  return (await resp.json()) as DocumentAnalysisResponse;
}

export async function confirmDocumentFacts(
  sessionId: string,
  guestToken: string,
  facts: Array<{
    fact_key: string;
    value: unknown;
    value_type: "string" | "number" | "boolean" | "date" | "list";
  }>
): Promise<EligibilitySummaryResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/documents/confirm`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      facts,
      explicit_confirmation: true,
    }),
  });
  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new Error(err.detail ?? `Confirmation failed (${resp.status})`);
  }
  return (await resp.json()) as EligibilitySummaryResponse;
}

export type DocStatus =
  | "AVAILABLE"
  | "MISSING"
  | "CONDITIONAL"
  | "NEEDS_VERIFICATION"
  | "NOT_APPLICABLE";

export interface DocumentMemberStatus {
  doc_type_id: string;
  title: Record<string, string>;
  category: string;
  is_mandatory: boolean;
  status: DocStatus;
  issuing_service_id?: string | null;
  generated_during_application: boolean;
  reason: string;
}

export interface DocumentGroupEvaluation {
  group_id: string;
  logic: "ALL" | "ANY";
  title: Record<string, string>;
  group_satisfied: boolean;
  members: DocumentMemberStatus[];
}

export interface ResolutionStep {
  step_order: number;
  service_id: string;
  title: Record<string, string>;
  edge_type: string;
  resolves_doc_type_ids: string[];
  service_available: boolean;
  official_channels: string[];
  requirements: string[];
  fees?: Record<string, unknown> | null;
  processing_time?: Record<string, unknown> | null;
  unavailable_reason?: string | null;
}

export interface DocumentChecklistResponse {
  session_id: string;
  target_type: "scheme" | "service";
  target_id: string;
  target_title: Record<string, string>;
  groups: DocumentGroupEvaluation[];
  summary_counts: Record<string, number>;
  resolution_timeline: ResolutionStep[];
  cycle_detected: boolean;
  cycle_warnings: string[];
  notice: string;
}

export async function fetchDocumentChecklist(
  sessionId: string,
  guestToken: string,
  targetType?: "scheme" | "service",
  targetId?: string
): Promise<DocumentChecklistResponse> {
  const params = new URLSearchParams({ session_id: sessionId });
  if (targetType) params.set("target_type", targetType);
  if (targetId) params.set("target_id", targetId);
  const resp = await fetch(`${API_BASE}/api/v1/documents/checklist?${params.toString()}`, {
    headers: {
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
  });
  if (!resp.ok) {
    throw new Error(`Failed to load document checklist (${resp.status})`);
  }
  return (await resp.json()) as DocumentChecklistResponse;
}

export async function updateDocumentPossession(
  sessionId: string,
  guestToken: string,
  payload: {
    doc_type_id: string;
    possession_status: "AVAILABLE" | "MISSING" | "NEEDS_VERIFICATION";
    target_type?: "scheme" | "service";
    target_id?: string;
  }
): Promise<DocumentChecklistResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/documents/possession`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({ session_id: sessionId, ...payload }),
  });
  if (!resp.ok) {
    throw new Error(`Failed to update document status (${resp.status})`);
  }
  return (await resp.json()) as DocumentChecklistResponse;
}
