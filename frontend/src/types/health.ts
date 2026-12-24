export interface SectorSummary {
  id: string;
  name: string;
  target_scheme_count: number;
}

export interface ArchitectureCapacity {
  target_schemes: number;
  target_sectors: number;
  target_services: number;
  sectors: SectorSummary[];
  supported_locales: string[];
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  timestamp_utc: string;
  database_mode: "emulator" | "configured" | "unconfigured" | string;
  architecture: ArchitectureCapacity;
}
