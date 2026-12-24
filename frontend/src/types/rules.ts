import type { LocalizedText } from "./catalogue";

export type RuleOperator =
  | "AND"
  | "OR"
  | "NOT"
  | "EQ"
  | "NEQ"
  | "IN"
  | "NOT_IN"
  | "LT"
  | "LTE"
  | "GT"
  | "GTE"
  | "BETWEEN";

export interface RuleNode {
  rule_id: string;
  operator: RuleOperator;
  fact_key?: string | null;
  value?: unknown;
  values?: unknown[] | null;
  min_value?: number | string | null;
  max_value?: number | string | null;
  children: RuleNode[];
  evidence_source_version_id?: string | null;
  description?: LocalizedText | null;
}

export interface QuestionOption {
  value: string;
  label: LocalizedText;
}

export interface QuestionField {
  fact_key: string;
  input_type: "multiple_choice" | "boolean" | "numeric" | "date" | "text";
  prompt: LocalizedText;
  help_text?: LocalizedText | null;
  options: QuestionOption[];
  high_impact_confirmation: boolean;
}
