import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  confirmCitizenFact,
  fetchQuestionnaire,
  skipCitizenFact,
  type AdaptiveQuestion,
  type EligibilitySummaryResponse,
  type SchemeEligibilityResult,
} from "../api/eligibility";
import { transcribeAudio } from "../api/speech";
import { useVoiceRecorder } from "../hooks/useVoiceRecorder";
import { useSession } from "../state/SessionContext";

function resolveMap(map: Record<string, string>, locale: string, fallback = ""): string {
  return map[locale] || map["en-IN"] || Object.values(map)[0] || fallback;
}

export function EligibilityPage() {
  const { t } = useTranslation();
  const { session, guestToken, locale } = useSession();
  const recorder = useVoiceRecorder();

  const [data, setData] = useState<EligibilitySummaryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [questionIdx, setQuestionIdx] = useState(0);
  const [answerDraft, setAnswerDraft] = useState("");
  const [voiceTranscript, setVoiceTranscript] = useState<string | null>(null);
  const [transcribing, setTranscribing] = useState(false);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    if (!session || !guestToken) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetchQuestionnaire(session.session_id, guestToken);
      setData(res);
      setQuestionIdx(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load eligibility screening.");
    } finally {
      setLoading(false);
    }
  }, [session, guestToken]);

  useEffect(() => {
    void load();
  }, [load]);

  const activeQuestion: AdaptiveQuestion | undefined =
    data?.next_questions[Math.min(questionIdx, Math.max(0, (data?.next_questions.length ?? 1) - 1))];

  const handleConfirm = async (
    value: unknown,
    valueType: "string" | "number" | "boolean" | "date" | "list",
    provenance: "user_text" | "user_mcq" | "user_voice_confirmed"
  ) => {
    if (!session || !guestToken || !activeQuestion) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await confirmCitizenFact(session.session_id, guestToken, {
        fact_key: activeQuestion.fact_key,
        value,
        value_type: valueType,
        provenance,
      });
      setData(updated);
      setAnswerDraft("");
      setVoiceTranscript(null);
      setQuestionIdx(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save answer.");
    } finally {
      setSaving(false);
    }
  };

  const handleSkip = async () => {
    if (!session || !guestToken || !activeQuestion) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await skipCitizenFact(session.session_id, guestToken, activeQuestion.fact_key);
      setData(updated);
      setAnswerDraft("");
      setVoiceTranscript(null);
      setQuestionIdx(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not skip question.");
    } finally {
      setSaving(false);
    }
  };

  const handleVoiceAnswer = async () => {
    if (!session || !guestToken) return;
    if (!recorder.isRecording) {
      setVoiceTranscript(null);
      await recorder.startRecording();
      return;
    }
    const recorded = await recorder.stopRecording();
    if (!recorded) return;
    setTranscribing(true);
    try {
      const stt = await transcribeAudio(session.session_id, guestToken, recorded.blob, {
        languageCode: locale,
        mode: "codemix",
        durationSeconds: recorded.durationSeconds,
      });
      if (stt.transcript.trim()) {
        setAnswerDraft(stt.transcript.trim());
        setVoiceTranscript(stt.transcript.trim());
      } else {
        setError(t("needIntake.noiseOrEmpty"));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Voice transcription failed.");
    } finally {
      setTranscribing(false);
    }
  };

  const renderSchemeGroup = (
    heading: string,
    badgeClass: string,
    items: SchemeEligibilityResult[]
  ) => {
    if (items.length === 0) return null;
    return (
      <div className="flex flex-col gap-2.5">
        <h2 className="text-sm font-bold text-[#1B365D]">{heading}</h2>
        {items.map((item) => (
          <article
            key={item.scheme_id}
            className="rounded-xl border border-[#CAD9E4] bg-white p-4 text-sm text-[#1B365D]"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Link
                to={`/schemes/${item.scheme_id}`}
                className="font-bold text-[#075A92] underline"
              >
                {resolveMap(item.title, locale, item.scheme_id)}
              </Link>
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}>
                {item.is_discovery_only ? "DISCOVERY_ONLY" : item.verdict}
              </span>
            </div>
            {item.is_discovery_only ? (
              <p className="mt-1.5 text-xs text-[#475569]">
                Complete workflow rules are not yet published for this scheme. Preliminary screening is unavailable.
              </p>
            ) : (
              <ul className="mt-2 flex flex-col gap-1 text-xs text-[#475569]">
                {[...item.satisfied_rules, ...item.unmet_rules, ...item.unknown_rules]
                  .slice(0, 6)
                  .map((r) => (
                    <li key={r.rule_id}>
                      <span className="font-semibold text-[#1B365D]">[{r.verdict}]</span>{" "}
                      {r.explanation}
                    </li>
                  ))}
              </ul>
            )}
          </article>
        ))}
      </div>
    );
  };

  if (!session) {
    return (
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-6">
        <h1 className="text-xl font-bold text-[#1B365D]">{t("stages.eligibilityTitle")}</h1>
        <p className="mt-2 text-sm text-[#475569]">{t("stages.eligibilityDesc")}</p>
        <Link
          to="/"
          className="mt-4 inline-flex min-h-[44px] items-center rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white"
        >
          {t("nav.need")}
        </Link>
      </section>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 sm:p-6">
        <h1 className="text-xl font-bold text-[#1B365D] sm:text-2xl">
          {t("stages.eligibilityTitle")}
        </h1>
        <p className="mt-1 text-xs font-medium text-[#475569]">
          {data?.disclaimer ??
            "Preliminary screening only. Official eligibility and approval rest solely with the government authority."}
        </p>

        {error && (
          <div
            role="alert"
            className="mt-3 rounded-xl border border-[#B91C1C]/30 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-[#B91C1C]"
          >
            {error}
          </div>
        )}

        {loading && <p className="mt-4 text-sm text-[#475569]">{t("discovery.loading")}</p>}

        {data && activeQuestion && (
          <div className="mt-4 rounded-xl border border-[#075A92]/30 bg-white p-4">
            <div className="flex items-center justify-between text-xs text-[#475569]">
              <span>
                Question {questionIdx + 1} of {data.next_questions.length}
              </span>
              <span>Covers {activeQuestion.used_by_scheme_ids.length} scheme(s)</span>
            </div>
            <h2 className="mt-2 text-base font-bold text-[#1B365D]">
              {resolveMap(activeQuestion.prompt, locale, activeQuestion.fact_key)}
            </h2>

            {activeQuestion.input_type === "multiple_choice" && (
              <div className="mt-3 flex flex-wrap gap-2">
                {activeQuestion.options.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    disabled={saving}
                    onClick={() => void handleConfirm(opt.value, "string", "user_mcq")}
                    className="min-h-[44px] cursor-pointer rounded-xl border border-[#075A92]/30 bg-[#F5F9FC] px-4 text-sm font-semibold text-[#1B365D] hover:bg-[#E3F2FD]"
                  >
                    {resolveMap(opt.label, locale, opt.value)}
                  </button>
                ))}
              </div>
            )}

            {activeQuestion.input_type === "boolean" && (
              <div className="mt-3 flex gap-2">
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => void handleConfirm(true, "boolean", "user_mcq")}
                  className="min-h-[44px] cursor-pointer rounded-xl border border-[#075A92]/30 bg-[#F5F9FC] px-5 text-sm font-semibold text-[#1B365D]"
                >
                  Yes
                </button>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => void handleConfirm(false, "boolean", "user_mcq")}
                  className="min-h-[44px] cursor-pointer rounded-xl border border-[#075A92]/30 bg-[#F5F9FC] px-5 text-sm font-semibold text-[#1B365D]"
                >
                  No
                </button>
              </div>
            )}

            {(activeQuestion.input_type === "numeric" ||
              activeQuestion.input_type === "date" ||
              activeQuestion.input_type === "text") && (
              <div className="mt-3 flex flex-col gap-2">
                <input
                  type={
                    activeQuestion.input_type === "numeric"
                      ? "number"
                      : activeQuestion.input_type === "date"
                        ? "date"
                        : "text"
                  }
                  value={answerDraft}
                  onChange={(e) => setAnswerDraft(e.target.value)}
                  aria-label={resolveMap(activeQuestion.prompt, locale, activeQuestion.fact_key)}
                  className="min-h-[44px] rounded-xl border border-[#CAD9E4] px-3 text-sm text-[#1B365D]"
                />
                {voiceTranscript && (
                  <p className="text-xs font-medium text-[#0D6862]">
                    {t("needIntake.transcriptReady")}
                  </p>
                )}
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={transcribing}
                    onClick={() => void handleVoiceAnswer()}
                    className="min-h-[44px] cursor-pointer rounded-xl border border-[#0D6862]/40 bg-white px-3.5 text-xs font-semibold text-[#0D6862]"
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
                    disabled={saving || !answerDraft.trim()}
                    onClick={() =>
                      void handleConfirm(
                        activeQuestion.input_type === "numeric"
                          ? Number(answerDraft)
                          : answerDraft.trim(),
                        activeQuestion.input_type === "numeric"
                          ? "number"
                          : activeQuestion.input_type === "date"
                            ? "date"
                            : "string",
                        voiceTranscript ? "user_voice_confirmed" : "user_text"
                      )
                    }
                    className="min-h-[44px] cursor-pointer rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white disabled:opacity-50"
                  >
                    Confirm Answer
                  </button>
                </div>
              </div>
            )}

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#CAD9E4] pt-3">
              <button
                type="button"
                disabled={questionIdx === 0}
                onClick={() => setQuestionIdx((i) => Math.max(0, i - 1))}
                className="min-h-[40px] cursor-pointer rounded-lg border border-[#CAD9E4] px-3 text-xs font-semibold text-[#1B365D] disabled:opacity-40"
              >
                Back
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleSkip()}
                className="min-h-[40px] cursor-pointer rounded-lg border border-[#CAD9E4] px-3 text-xs font-semibold text-[#475569] hover:bg-[#F5F9FC]"
              >
                I don&apos;t know
              </button>
            </div>
          </div>
        )}

        {data && data.confirmed_facts.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-[#475569]">Confirmed facts:</span>
            {data.confirmed_facts.map((f) => (
              <span
                key={f.fact_key}
                className="inline-flex items-center gap-1.5 rounded-full border border-[#0D6862]/30 bg-white px-3 py-1 text-xs text-[#1B365D]"
              >
                <span>
                  {f.fact_key}: <strong>{String(f.value)}</strong>
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setAnswerDraft(String(f.value));
                    void handleSkip();
                  }}
                  className="text-[11px] font-semibold text-[#075A92] underline"
                >
                  Edit
                </button>
              </span>
            ))}
          </div>
        )}

        {data && (
          <div className="mt-5 flex flex-col gap-4">
            {renderSchemeGroup(
              "Potentially Eligible (Preliminary Screening)",
              "bg-emerald-50 text-emerald-800 border border-emerald-200",
              data.eligible
            )}
            {renderSchemeGroup(
              "More Information Needed",
              "bg-amber-50 text-amber-800 border border-amber-200",
              data.needs_info
            )}
            {renderSchemeGroup(
              "Criteria Not Met",
              "bg-red-50 text-red-800 border border-red-200",
              data.unmet
            )}
            {renderSchemeGroup(
              "Discovery Only (No Workflow Rules Published)",
              "bg-slate-100 text-slate-700 border border-slate-300",
              data.discovery_only
            )}
          </div>
        )}
      </section>
    </div>
  );
}
