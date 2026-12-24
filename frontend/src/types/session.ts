import type { SupportedLocale } from "./catalogue";

export type WorkflowStage =
  | "locale_select"
  | "need_intake"
  | "eligibility"
  | "scheme_details"
  | "document_resolution"
  | "application_guide"
  | "readiness_review"
  | "follow_up";

export interface CitizenSession {
  session_id: string;
  locale: SupportedLocale;
  consent_accepted: boolean;
  stage: WorkflowStage;
  selected_scheme_id?: string | null;
  selected_scheme_version_id?: string | null;
  candidate_scheme_ids: string[];
  skipped_fact_keys: string[];
  created_at: string;
  updated_at: string;
  expires_at: string;
}

export interface ConfirmedFact {
  fact_id: string;
  session_id: string;
  fact_key: string;
  value: unknown;
  value_type: "string" | "number" | "boolean" | "date" | "list";
  provenance: "user_text" | "user_mcq" | "user_voice_confirmed" | "ocr_confirmed";
  explicit_confirmation: boolean;
  confirmed_at: string;
}

export type TriStateVerdict = "PASS" | "FAIL" | "UNKNOWN";

export interface EligibilityEvaluation {
  evaluation_id: string;
  session_id: string;
  scheme_id: string;
  scheme_version_id: string;
  verdict: TriStateVerdict;
  satisfied_rule_ids: string[];
  unmet_rule_ids: string[];
  unknown_rule_ids: string[];
  is_outdated: boolean;
  evaluated_at: string;
}

export type PlanStatus =
  | "DRAFT"
  | "SCREENING"
  | "BLOCKED"
  | "READY_FOR_REVIEW"
  | "HANDED_OFF"
  | "SUBMISSION_REPORTED"
  | "CORRECTION_REPORTED"
  | "OUTCOME_REPORTED"
  | "CLOSED";

export type PlanTaskStatus =
  | "PENDING"
  | "IN_PROGRESS"
  | "BLOCKED"
  | "COMPLETED_BY_USER"
  | "SKIPPED";

export interface PlanTask {
  task_id: string;
  plan_id: string;
  session_id: string;
  step_number: number;
  title: string;
  is_mandatory: boolean;
  prerequisite_task_ids: string[];
  status: PlanTaskStatus;
}

export interface ApplicationPlan {
  plan_id: string;
  session_id: string;
  scheme_id: string;
  scheme_version_id: string;
  revision: number;
  status: PlanStatus;
  created_at: string;
  updated_at: string;
}

export interface StatusEvent {
  event_id: string;
  session_id: string;
  plan_id: string;
  status: PlanStatus;
  provenance: "citizen_self_reported" | "system" | "official_verified";
  masked_reference_number?: string | null;
  recorded_at: string;
}
