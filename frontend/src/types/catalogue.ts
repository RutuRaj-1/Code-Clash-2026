export type SectorId =
  | "social_welfare"
  | "energy_ev"
  | "finance_banking"
  | "education"
  | "women_empowerment"
  | "agriculture_rural"
  | "healthcare_insurance";

export type SupportedLocale =
  | "en-IN"
  | "hi-IN"
  | "mr-IN"
  | "bn-IN"
  | "te-IN"
  | "ta-IN"
  | "gu-IN";

export type LifecycleStatus =
  | "DRAFT"
  | "REVIEWED_DISCOVERY"
  | "WORKFLOW_READY"
  | "STALE"
  | "ARCHIVED";

export type TranslationStatus = "verified" | "machine_translated" | "pending";

export interface LocalizedText {
  translations: Partial<Record<SupportedLocale, string>>;
  translation_status?: Partial<Record<SupportedLocale, TranslationStatus>>;
}

export type SourceVerificationStatus = "PENDING" | "APPROVED" | "REJECTED" | "EXPIRED";

export type SnapshotStatus =
  | "live_verified"
  | "curated_checksum_pending_live_snapshot"
  | "blocked_robots_captcha"
  | "inaccessible";

export interface SourceRecord {
  source_id: string;
  authority: string;
  official_url: string;
  source_type: "portal" | "gazette" | "pib" | "gr" | "guidelines";
  verification_status: SourceVerificationStatus;
  is_synthetic: boolean;
}

export interface SourceVersion {
  source_version_id: string;
  source_id: string;
  content_sha256: string;
  retrieved_at: string;
  effective_from?: string | null;
  effective_until?: string | null;
  snapshot_status: SnapshotStatus;
  is_synthetic: boolean;
}

export interface JurisdictionScope {
  level: "central" | "state" | "ut" | "joint";
  state_code: string;
}

export interface BenefitDetail {
  benefit_type:
    | "cash_transfer"
    | "subsidy"
    | "scholarship"
    | "insurance"
    | "credit"
    | "in_kind"
    | "unknown";
  amount_inr?: number | null;
  amount_status: "published" | "varies" | "unknown";
  unknown_reason?: string | null;
  summary: LocalizedText;
}

export type ApplicationChannel =
  | "official_portal"
  | "csc_assisted"
  | "bank"
  | "institution"
  | "offline"
  | "hybrid";

export interface ApplicationStepDoc {
  step_number: number;
  step_id: string;
  title: LocalizedText;
  description: LocalizedText;
  channel: ApplicationChannel;
  portal_url?: string | null;
  required_doc_group_ids: string[];
}

export type BeneficiaryType =
  | "individual"
  | "household"
  | "senior_citizen"
  | "student"
  | "woman"
  | "farmer"
  | "business"
  | "artisan"
  | "shg_collective"
  | "disabled";

export interface Scheme {
  scheme_id: string;
  canonical_slug: string;
  sector: SectorId;
  title: LocalizedText;
  short_description: LocalizedText;
  jurisdiction: JurisdictionScope;
  beneficiaries: BeneficiaryType[];
  benefits: BenefitDetail;
  eligibility_summary: LocalizedText;
  rule_group_id?: string | null;
  document_group_ids: string[];
  application_channels: ApplicationChannel[];
  official_portal_url?: string | null;
  deadline_status: "published" | "ongoing" | "closed" | "unknown";
  deadline_date?: string | null;
  application_steps: ApplicationStepDoc[];
  active_version_id: string;
  source_version_ids: string[];
  lifecycle_status: LifecycleStatus;
  last_reviewed_at?: string | null;
  is_synthetic: boolean;
}

export interface SchemeVersion {
  scheme_version_id: string;
  scheme_id: string;
  version_number: number;
  lifecycle_status: LifecycleStatus;
  source_version_ids: string[];
  created_at: string;
  reviewer_id?: string | null;
  is_synthetic: boolean;
}

export interface ServiceFeeInfo {
  fee_inr?: number | null;
  fee_status: "published" | "free" | "varies" | "unknown";
  unknown_reason?: string | null;
}

export interface ProcessingTimeInfo {
  min_days?: number | null;
  max_days?: number | null;
  timeline_status: "published" | "varies" | "unknown";
  unknown_reason?: string | null;
}

export interface GovernmentService {
  service_id: string;
  canonical_slug: string;
  service_category:
    | "issuance"
    | "renewal"
    | "correction"
    | "verification"
    | "portal_registration"
    | "certificate";
  name: LocalizedText;
  purpose: LocalizedText;
  department: string;
  jurisdiction: JurisdictionScope;
  required_doc_group_ids: string[];
  prerequisite_fact_keys: string[];
  fees: ServiceFeeInfo;
  processing_time: ProcessingTimeInfo;
  official_channels: ApplicationChannel[];
  official_portal_url?: string | null;
  active_version_id?: string | null;
  source_version_ids: string[];
  lifecycle_status: LifecycleStatus;
  last_reviewed_at?: string | null;
  is_synthetic: boolean;
}
