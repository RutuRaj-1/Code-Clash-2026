import type { SupportedLocale } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface CitationItem {
  label: string;
  record_id?: string | null;
  official_url?: string | null;
}

export interface ProposedAction {
  action_type: "confirm_fact" | "update_task" | "open_stage";
  label: string;
  payload: Record<string, unknown>;
  requires_explicit_confirmation: true;
}

export interface CopilotTurnResponse {
  turn_id: string;
  session_id: string;
  stage: string;
  reply: string;
  tool_used: string;
  citations: CitationItem[];
  proposed_action?: ProposedAction | null;
  abstained: boolean;
  provider_used: "sarvam" | "gemini" | "deterministic_grounded";
  disclaimer: string;
}

export interface ConversationTurnRecord {
  turn_id: string;
  session_id: string;
  role: "citizen" | "assistant";
  text: string;
  stage: string;
  tool_used?: string | null;
  citations: CitationItem[];
  abstained: boolean;
  created_at: string;
}

export async function sendCopilotMessage(
  sessionId: string,
  guestToken: string,
  message: string,
  stage: string,
  locale: SupportedLocale
): Promise<CopilotTurnResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/copilot/message`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      message,
      stage,
      locale,
    }),
  });
  if (!resp.ok) {
    throw new Error(`Copilot unavailable (${resp.status})`);
  }
  return (await resp.json()) as CopilotTurnResponse;
}

export async function fetchCopilotHistory(
  sessionId: string,
  guestToken: string
): Promise<ConversationTurnRecord[]> {
  const resp = await fetch(
    `${API_BASE}/api/v1/copilot/history?session_id=${encodeURIComponent(sessionId)}`,
    {
      headers: {
        Authorization: `Bearer ${guestToken}`,
        "X-Session-Id": sessionId,
      },
    }
  );
  if (!resp.ok) return [];
  return (await resp.json()) as ConversationTurnRecord[];
}
