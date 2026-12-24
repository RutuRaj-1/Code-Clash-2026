import type { CitizenSession, SupportedLocale, WorkflowStage } from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

export interface SessionCreateResponse {
  session: CitizenSession;
  guest_token: string;
}

export async function createGuestSession(
  locale: SupportedLocale,
  consentAccepted: boolean
): Promise<SessionCreateResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ locale, consent_accepted: consentAccepted }),
  });
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({}));
    throw new Error(body.detail || `Failed to create session (${resp.status})`);
  }
  return (await resp.json()) as SessionCreateResponse;
}

export async function fetchGuestSession(
  sessionId: string,
  guestToken: string
): Promise<CitizenSession> {
  const resp = await fetch(`${API_BASE}/api/v1/sessions/${encodeURIComponent(sessionId)}`, {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${guestToken}`,
    },
  });
  if (!resp.ok) {
    throw new Error(`Session fetch failed (${resp.status})`);
  }
  return (await resp.json()) as CitizenSession;
}

export async function updateGuestSession(
  sessionId: string,
  guestToken: string,
  patch: {
    locale?: SupportedLocale;
    stage?: WorkflowStage;
    need_query?: string;
    selected_scheme_id?: string;
  }
): Promise<CitizenSession> {
  const resp = await fetch(`${API_BASE}/api/v1/sessions/${encodeURIComponent(sessionId)}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: `Bearer ${guestToken}`,
    },
    body: JSON.stringify(patch),
  });
  if (!resp.ok) {
    throw new Error(`Session update failed (${resp.status})`);
  }
  return (await resp.json()) as CitizenSession;
}

export async function deleteGuestSession(
  sessionId: string,
  guestToken: string
): Promise<void> {
  const resp = await fetch(`${API_BASE}/api/v1/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${guestToken}`,
    },
  });
  if (!resp.ok) {
    throw new Error(`Session delete failed (${resp.status})`);
  }
}
