const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

export interface PublicCatalogueItem {
  id: string;
  scheme_id?: string;
  service_id?: string;
  canonical_slug: string;
  sector?: string;
  service_category?: string;
  lifecycle_status: string;
  title?: { translations: Record<string, string> };
  name?: { translations: Record<string, string> };
  short_description?: { translations: Record<string, string> };
  purpose?: { translations: Record<string, string> };
  department?: string;
  official_portal_url?: string;
}

export interface PublicDiscoveryResponse {
  items: PublicCatalogueItem[];
  total_returned: number;
  published_only: boolean;
}

export async function fetchPublicSchemes(params: {
  sector?: string;
  q?: string;
  limit?: number;
  signal?: AbortSignal;
}): Promise<PublicDiscoveryResponse> {
  const qs = new URLSearchParams();
  if (params.sector) qs.set("sector", params.sector);
  if (params.q?.trim()) qs.set("q", params.q.trim());
  if (params.limit) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";

  const resp = await fetch(`${API_BASE}/api/v1/catalogue/schemes${suffix}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal: params.signal,
  });
  if (!resp.ok) {
    throw new Error(`Unable to load schemes (${resp.status})`);
  }
  return (await resp.json()) as PublicDiscoveryResponse;
}

export async function fetchPublicServices(params: {
  service_category?: string;
  q?: string;
  limit?: number;
  signal?: AbortSignal;
}): Promise<PublicDiscoveryResponse> {
  const qs = new URLSearchParams();
  if (params.service_category) qs.set("service_category", params.service_category);
  if (params.q?.trim()) qs.set("q", params.q.trim());
  if (params.limit) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";

  const resp = await fetch(`${API_BASE}/api/v1/catalogue/services${suffix}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal: params.signal,
  });
  if (!resp.ok) {
    throw new Error(`Unable to load services (${resp.status})`);
  }
  return (await resp.json()) as PublicDiscoveryResponse;
}
