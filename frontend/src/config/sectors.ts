import type { SectorSummary } from "../types/health";

export const PLATFORM_TARGETS = {
  schemes: 350,
  sectors: 7,
  services: 100,
} as const;

export const DEFAULT_SECTORS: SectorSummary[] = [
  { id: "social_welfare", name: "Social Welfare & Senior Citizen Support", target_scheme_count: 50 },
  { id: "energy_ev", name: "Energy & Electric Mobility", target_scheme_count: 50 },
  { id: "finance_banking", name: "Finance, Banking & Credit", target_scheme_count: 50 },
  { id: "education", name: "Education & Scholarships", target_scheme_count: 50 },
  { id: "women_empowerment", name: "Women & Child Empowerment", target_scheme_count: 50 },
  { id: "agriculture_rural", name: "Agriculture & Rural Development", target_scheme_count: 50 },
  { id: "healthcare_insurance", name: "Healthcare & Public Insurance", target_scheme_count: 50 },
];
