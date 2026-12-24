import type { SupportedLocale } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface TranscribeResult {
  transcript: string;
  language_code: string;
  mode: string;
  provider: string;
  model: string;
  empty_audio_or_noise: boolean;
}

export interface SynthesizeResult {
  audio_base64: string;
  mime_type: string;
  language_code: string;
  provider: string;
  model: string;
  text_char_count: number;
}

export class SpeechApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "SpeechApiError";
    this.status = status;
  }
}

export async function transcribeAudio(
  sessionId: string,
  guestToken: string,
  audioBlob: Blob,
  options: {
    languageCode?: SupportedLocale | "unknown";
    mode?: "codemix" | "transcribe";
    durationSeconds?: number;
  } = {}
): Promise<TranscribeResult> {
  const form = new FormData();
  const ext = audioBlob.type.includes("mp4")
    ? "m4a"
    : audioBlob.type.includes("ogg")
      ? "ogg"
      : "webm";
  form.append("file", audioBlob, `recording.${ext}`);
  form.append("session_id", sessionId);
  if (options.languageCode) {
    form.append("language_code", options.languageCode);
  }
  form.append("mode", options.mode ?? "codemix");
  if (typeof options.durationSeconds === "number") {
    form.append("duration_seconds", options.durationSeconds.toFixed(2));
  }

  const resp = await fetch(`${API_BASE}/api/v1/speech/transcribe`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: form,
  });

  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new SpeechApiError(
      err.detail ?? `Speech transcription failed (${resp.status})`,
      resp.status
    );
  }
  return (await resp.json()) as TranscribeResult;
}

export async function synthesizeSpeech(
  sessionId: string,
  guestToken: string,
  text: string,
  options: {
    languageCode?: SupportedLocale;
    pace?: number;
    outputAudioCodec?: "mp3" | "wav" | "opus";
  } = {}
): Promise<SynthesizeResult> {
  const resp = await fetch(`${API_BASE}/api/v1/speech/synthesize`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${guestToken}`,
      "X-Session-Id": sessionId,
    },
    body: JSON.stringify({
      session_id: sessionId,
      text,
      language_code: options.languageCode,
      pace: options.pace ?? 1.0,
      output_audio_codec: options.outputAudioCodec ?? "mp3",
    }),
  });

  if (!resp.ok) {
    const err = (await resp.json().catch(() => ({}))) as { detail?: string };
    throw new SpeechApiError(
      err.detail ?? `Speech synthesis failed (${resp.status})`,
      resp.status
    );
  }
  return (await resp.json()) as SynthesizeResult;
}
