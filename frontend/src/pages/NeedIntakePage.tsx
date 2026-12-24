import { useEffect, useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import {
  queryUnifiedDiscovery,
  type DiscoveryMatch,
  type UnifiedDiscoveryResponse,
} from "../api/discovery";
import { synthesizeSpeech, transcribeAudio } from "../api/speech";
import { useVoiceRecorder } from "../hooks/useVoiceRecorder";
import { useSession } from "../state/SessionContext";

interface ConversationTurn {
  id: string;
  role: "citizen" | "assistant";
  text: string;
  discovery?: UnifiedDiscoveryResponse;
}

function resolveLocalized(map: Record<string, string>, locale: string, fallback: string): string {
  return map[locale] || map["en-IN"] || Object.values(map)[0] || fallback;
}

export function NeedIntakePage() {
  const { t } = useTranslation();
  const { session, guestToken, locale, initializing, startSession } = useSession();
  const recorder = useVoiceRecorder();

  const [consentChecked, setConsentChecked] = useState(false);
  const [consentError, setConsentError] = useState<string | null>(null);
  const [inputText, setInputText] = useState("");
  const [turns, setTurns] = useState<ConversationTurn[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const [transcribing, setTranscribing] = useState(false);
  const [transcriptReady, setTranscriptReady] = useState(false);
  const [voiceModeEnabled, setVoiceModeEnabled] = useState(false);
  const [speechError, setSpeechError] = useState<string | null>(null);
  const [playingTurnId, setPlayingTurnId] = useState<string | null>(null);
  const [synthesizingTurnId, setSynthesizingTurnId] = useState<string | null>(null);

  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stopAudioPlayback = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.src = "";
      audioRef.current = null;
    }
    setPlayingTurnId(null);
  };

  useEffect(() => stopAudioPlayback, []);

  const recorderAlertMessage = (() => {
    if (!recorder.errorCode) return null;
    if (recorder.errorCode === "mic_denied") return t("needIntake.micDenied");
    if (recorder.errorCode === "mic_not_found") return t("needIntake.micNotFound");
    if (recorder.errorCode === "unsupported_browser") return t("needIntake.micUnsupported");
    return t("needIntake.noiseOrEmpty");
  })();

  const handleStartSession = async () => {
    setConsentError(null);
    if (!consentChecked) {
      setConsentError(t("session.consentRequired"));
      return;
    }
    try {
      await startSession(true);
    } catch (err) {
      setConsentError(err instanceof Error ? err.message : "Failed to start session");
    }
  };

  const handleMicToggle = async () => {
    if (!session || !guestToken) return;
    setSpeechError(null);
    setTranscriptReady(false);
    recorder.clearError();

    if (!recorder.isRecording) {
      stopAudioPlayback();
      await recorder.startRecording();
      return;
    }

    const recorded = await recorder.stopRecording();
    if (!recorded) return;

    setTranscribing(true);
    try {
      const result = await transcribeAudio(session.session_id, guestToken, recorded.blob, {
        languageCode: locale,
        mode: "codemix",
        durationSeconds: recorded.durationSeconds,
      });
      if (result.empty_audio_or_noise || !result.transcript.trim()) {
        setSpeechError(t("needIntake.noiseOrEmpty"));
        return;
      }
      setInputText((prev) =>
        prev.trim() ? `${prev.trim()} ${result.transcript.trim()}` : result.transcript.trim()
      );
      setTranscriptReady(true);
    } catch (err) {
      setSpeechError(
        err instanceof Error ? err.message : "Voice transcription failed. Please type below."
      );
    } finally {
      setTranscribing(false);
    }
  };

  const handlePlayTurn = async (turnId: string, text: string) => {
    if (!session || !guestToken) return;
    if (playingTurnId === turnId) {
      stopAudioPlayback();
      return;
    }

    stopAudioPlayback();
    setSpeechError(null);
    setSynthesizingTurnId(turnId);
    try {
      const synth = await synthesizeSpeech(session.session_id, guestToken, text, {
        languageCode: locale,
        outputAudioCodec: "mp3",
      });
      const audio = new Audio(`data:${synth.mime_type};base64,${synth.audio_base64}`);
      audioRef.current = audio;
      setPlayingTurnId(turnId);
      audio.onended = () => setPlayingTurnId(null);
      audio.onerror = () => setPlayingTurnId(null);
      await audio.play();
    } catch (err) {
      setSpeechError(err instanceof Error ? err.message : "Audio playback unavailable.");
      setPlayingTurnId(null);
    } finally {
      setSynthesizingTurnId(null);
    }
  };

  const summarizeDiscovery = (res: UnifiedDiscoveryResponse): string => {
    if (res.status === "EMPTY_CATALOGUE") return t("needIntake.emptyCatalogueNotice");
    if (res.status === "NEEDS_CLARIFICATION") {
      return res.clarification_prompt ?? t("needIntake.noMatchNotice");
    }
    if (res.status === "NO_MATCH") return t("needIntake.noMatchNotice");
    return t("needIntake.matchesFoundNotice", {
      schemes: res.schemes.length,
      services: res.services.length,
    });
  };

  const handleSubmitTurn = async (event: FormEvent) => {
    event.preventDefault();
    const trimmed = inputText.trim();
    if (!trimmed || !session || !guestToken) return;

    setSubmitting(true);
    setTranscriptReady(false);
    setSpeechError(null);
    const userTurnId = `u_${Date.now()}`;
    const assistantTurnId = `a_${Date.now() + 1}`;

    setTurns((prev) => [...prev, { id: userTurnId, role: "citizen", text: trimmed }]);
    setInputText("");

    try {
      const result = await queryUnifiedDiscovery(session.session_id, guestToken, trimmed, locale);
      const summaryText = summarizeDiscovery(result);
      setTurns((prev) => [
        ...prev,
        { id: assistantTurnId, role: "assistant", text: summaryText, discovery: result },
      ]);
      if (voiceModeEnabled) {
        void handlePlayTurn(assistantTurnId, summaryText);
      }
    } catch (err) {
      const errText =
        err instanceof Error ? err.message : "Discovery service temporarily unavailable.";
      setTurns((prev) => [...prev, { id: assistantTurnId, role: "assistant", text: errText }]);
    } finally {
      setSubmitting(false);
    }
  };

  const renderMatchCard = (item: DiscoveryMatch) => (
    <div
      key={`${item.record_type}_${item.record_id}`}
      className="rounded-xl border border-[#CAD9E4] bg-[#F5F9FC] p-3 text-xs text-[#1B365D]"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-bold">
          {resolveLocalized(item.title, locale, item.canonical_slug)}
        </span>
        <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-[#0D6862] border border-[#0D6862]/25">
          {item.lifecycle_status} · {item.verification_status}
        </span>
      </div>
      {Object.keys(item.summary).length > 0 && (
        <p className="mt-1 text-[#475569]">
          {resolveLocalized(item.summary, locale, "")}
        </p>
      )}
      {item.relevance_reasons.length > 0 && (
        <p className="mt-1.5 text-[11px] text-[#075A92]">
          {item.relevance_reasons.join(" · ")}
        </p>
      )}
      {item.official_urls.length > 0 && (
        <div className="mt-1.5 flex flex-wrap gap-2">
          {item.official_urls.map((url) => (
            <a
              key={url}
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[11px] font-semibold text-[#075A92] underline"
            >
              {t("needIntake.officialSource")} ↗
            </a>
          ))}
        </div>
      )}
    </div>
  );

  return (
    <div className="flex flex-col gap-5">
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 sm:p-6">
        <h1 className="text-xl font-bold text-[#1B365D] sm:text-2xl">
          {t("needIntake.heading")}
        </h1>
        <p className="mt-1.5 text-sm text-[#475569]">{t("needIntake.subheading")}</p>

        {!initializing && !session && (
          <div className="mt-4 rounded-xl border border-[#CAD9E4] bg-white p-4">
            <label className="flex min-h-[44px] cursor-pointer items-start gap-3 text-sm text-[#1B365D]">
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(e) => setConsentChecked(e.target.checked)}
                className="mt-1 h-5 w-5 shrink-0 accent-[#075A92]"
              />
              <span>{t("session.consentPrompt")}</span>
            </label>
            {consentError && (
              <p role="alert" className="mt-2 text-xs font-medium text-[#B91C1C]">
                {consentError}
              </p>
            )}
            <button
              type="button"
              onClick={() => void handleStartSession()}
              className="mt-3 min-h-[48px] w-full cursor-pointer rounded-xl bg-[#075A92] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#054673] sm:w-auto"
            >
              {t("session.startSession")}
            </button>
          </div>
        )}

        {session && (
          <div className="mt-4 flex flex-col gap-4">
            <div className="flex items-center justify-between rounded-xl border border-[#0D6862]/25 bg-white px-3.5 py-2 text-xs font-semibold text-[#0D6862]">
              <span>{t("session.activeSession")}</span>
              <span className="text-[#475569]">{session.locale}</span>
            </div>

            {turns.length > 0 && (
              <div className="flex flex-col gap-2.5" aria-live="polite">
                {turns.map((turn) => (
                  <div
                    key={turn.id}
                    className={`rounded-xl px-4 py-3 text-sm ${
                      turn.role === "citizen"
                        ? "ml-6 border border-[#075A92]/20 bg-[#E3F2FD] text-[#1B365D]"
                        : "mr-6 border border-[#CAD9E4] bg-white text-[#1B365D]"
                    }`}
                  >
                    <p>{turn.text}</p>

                    {turn.discovery && turn.discovery.intent.potential_facts.length > 0 && (
                      <div className="mt-2 rounded-lg border border-[#F59E0B]/40 bg-amber-50 px-2.5 py-1.5 text-xs text-[#92400E]">
                        <span className="font-semibold">
                          {t("needIntake.unconfirmedFactsNotice")}{" "}
                        </span>
                        {turn.discovery.intent.potential_facts
                          .map((f) => `${f.fact_key}=${String(f.value)}`)
                          .join(", ")}
                      </div>
                    )}

                    {turn.discovery &&
                      (turn.discovery.schemes.length > 0 || turn.discovery.services.length > 0) && (
                        <div className="mt-3 flex flex-col gap-2">
                          {turn.discovery.schemes.map(renderMatchCard)}
                          {turn.discovery.services.map(renderMatchCard)}
                        </div>
                      )}

                    {turn.role === "assistant" && (
                      <div className="mt-2 flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => void handlePlayTurn(turn.id, turn.text)}
                          disabled={synthesizingTurnId === turn.id}
                          className="min-h-[36px] cursor-pointer rounded-lg border border-[#0D6862]/30 bg-[#F5F9FC] px-3 text-xs font-semibold text-[#0D6862] hover:bg-[#E3F2FD] disabled:opacity-60"
                        >
                          {synthesizingTurnId === turn.id
                            ? t("needIntake.synthesizing")
                            : playingTurnId === turn.id
                              ? t("needIntake.stopAudio")
                              : t("needIntake.playAudio")}
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            {(recorderAlertMessage || speechError) && (
              <div
                role="alert"
                className="rounded-xl border border-[#B91C1C]/30 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-[#B91C1C]"
              >
                {recorderAlertMessage ?? speechError}
              </div>
            )}

            <form onSubmit={(e) => void handleSubmitTurn(e)} className="flex flex-col gap-2.5">
              <textarea
                rows={3}
                value={inputText}
                onChange={(e) => {
                  setInputText(e.target.value);
                  setTranscriptReady(false);
                }}
                placeholder={t("needIntake.placeholder")}
                aria-label={t("needIntake.heading")}
                className="w-full rounded-xl border border-[#CAD9E4] bg-white p-3 text-sm text-[#1B365D] placeholder:text-[#475569]/70 focus:border-[#075A92] focus:outline-none"
              />
              {transcriptReady && (
                <p className="text-xs font-medium text-[#0D6862]">
                  {t("needIntake.transcriptReady")}
                </p>
              )}
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => void handleMicToggle()}
                  disabled={transcribing}
                  aria-pressed={recorder.isRecording}
                  className={`min-h-[48px] cursor-pointer rounded-xl border px-3.5 text-xs font-semibold transition ${
                    recorder.isRecording
                      ? "border-[#B91C1C] bg-red-50 text-[#B91C1C]"
                      : "border-[#0D6862]/40 bg-white text-[#0D6862] hover:bg-[#E3F2FD]"
                  } disabled:opacity-60`}
                >
                  {transcribing
                    ? t("needIntake.transcribing")
                    : recorder.isRecording
                      ? t("needIntake.micStopLabel", {
                          seconds: recorder.elapsedSeconds,
                          max: recorder.maxSeconds,
                        })
                      : t("needIntake.micLabel")}
                </button>
                <button
                  type="button"
                  onClick={() => setVoiceModeEnabled((v) => !v)}
                  aria-pressed={voiceModeEnabled}
                  className={`min-h-[48px] cursor-pointer rounded-xl border px-3.5 text-xs font-semibold transition ${
                    voiceModeEnabled
                      ? "border-[#0D6862] bg-[#0D6862] text-white"
                      : "border-[#0D6862]/30 bg-white text-[#0D6862] hover:bg-[#E3F2FD]"
                  }`}
                >
                  {t("needIntake.voiceConversationLabel", {
                    state: voiceModeEnabled ? t("needIntake.voiceOn") : t("needIntake.voiceOff"),
                  })}
                </button>
                <button
                  type="submit"
                  disabled={submitting || transcribing || !inputText.trim()}
                  className="ml-auto min-h-[48px] cursor-pointer rounded-xl bg-[#075A92] px-5 text-sm font-semibold text-white hover:bg-[#054673] disabled:opacity-50"
                >
                  {t("needIntake.send")}
                </button>
              </div>
            </form>
          </div>
        )}
      </section>
    </div>
  );
}
