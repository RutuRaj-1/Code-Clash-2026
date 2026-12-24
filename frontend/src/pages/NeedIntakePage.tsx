import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useSession } from "../state/SessionContext";

interface ConversationTurn {
  id: string;
  role: "citizen" | "assistant";
  text: string;
}

export function NeedIntakePage() {
  const { t } = useTranslation();
  const { session, initializing, startSession, updateStage } = useSession();
  const [consentChecked, setConsentChecked] = useState(false);
  const [consentError, setConsentError] = useState<string | null>(null);
  const [inputText, setInputText] = useState("");
  const [turns, setTurns] = useState<ConversationTurn[]>([]);
  const [submitting, setSubmitting] = useState(false);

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

  const handleSubmitTurn = async (event: FormEvent) => {
    event.preventDefault();
    const trimmed = inputText.trim();
    if (!trimmed || !session) return;

    setSubmitting(true);
    setTurns((prev) => [
      ...prev,
      { id: `u_${Date.now()}`, role: "citizen", text: trimmed },
      { id: `a_${Date.now() + 1}`, role: "assistant", text: t("needIntake.speechPendingNotice") },
    ]);
    setInputText("");
    try {
      await updateStage("need_intake", trimmed);
    } finally {
      setSubmitting(false);
    }
  };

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
                    {turn.text}
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={(e) => void handleSubmitTurn(e)} className="flex flex-col gap-2.5">
              <textarea
                rows={3}
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder={t("needIntake.placeholder")}
                aria-label={t("needIntake.heading")}
                className="w-full rounded-xl border border-[#CAD9E4] bg-white p-3 text-sm text-[#1B365D] placeholder:text-[#475569]/70 focus:border-[#075A92] focus:outline-none"
              />
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled
                  title={t("needIntake.micLabel")}
                  className="min-h-[48px] rounded-xl border border-[#0D6862]/30 bg-white px-3.5 text-xs font-semibold text-[#0D6862] opacity-70"
                >
                  {t("needIntake.micLabel")}
                </button>
                <button
                  type="button"
                  disabled
                  title={t("needIntake.voiceConversationLabel")}
                  className="min-h-[48px] rounded-xl border border-[#0D6862]/30 bg-white px-3.5 text-xs font-semibold text-[#0D6862] opacity-70"
                >
                  {t("needIntake.voiceConversationLabel")}
                </button>
                <button
                  type="submit"
                  disabled={submitting || !inputText.trim()}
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
