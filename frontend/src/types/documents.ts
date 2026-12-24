import type { LocalizedText } from "./catalogue";
import type { RuleNode } from "./rules";

export type DocumentCategory =
  | "identity"
  | "residence"
  | "income"
  | "education"
  | "caste_category"
  | "bank"
  | "medical"
  | "land"
  | "other";

export interface DocumentType {
  doc_type_id: string;
  name: LocalizedText;
  category: DocumentCategory;
  issuing_service_id?: string | null;
  generated_during_application: boolean;
  is_synthetic: boolean;
}

export interface DocumentGroupMember {
  doc_type_id: string;
  is_mandatory: boolean;
  condition_rule?: RuleNode | null;
}

export interface DocumentGroup {
  group_id: string;
  logic: "ALL" | "ANY";
  title: LocalizedText;
  condition_rule?: RuleNode | null;
  members: DocumentGroupMember[];
  is_synthetic: boolean;
}

export type PrerequisiteEdgeType =
  | "ISSUES"
  | "RENEWS"
  | "CORRECTS"
  | "PREREQUISITE_OF";

export interface PrerequisiteEdge {
  edge_id: string;
  source_entity_type: "scheme" | "service" | "document";
  source_entity_id: string;
  target_service_id: string;
  required_doc_type_id?: string | null;
  edge_type: PrerequisiteEdgeType;
  priority: number;
  is_synthetic: boolean;
}
