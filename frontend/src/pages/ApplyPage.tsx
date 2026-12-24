import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  fetchCurrentPlan,
  fetchHelperShareSummary,
  generatePlan,
  updatePlanTask,
  type HelperShareSummary,
  type PlanBundleResponse,
  type TaskDisplayStatus,
} from "../api/plans";
import { synthesizeSpeech } from "../api/speech";
import { useSession } from "../state/SessionContext";

function resolveMap(map: Record<string, string>, locale: string, fallback = ""): string {
  return map[locale] || map["en-IN"] || Object.values(map)[0] || fallback;
}

export function ApplyPage() {
  const { t } = useTranslation();
  const { session, guestToken, locale } = useSession();

  const [bundle, setBundle] = useState<PlanBundleResponse | null>(null);
  const [shareSummary, setShareSummary] = useState<HelperShareSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  const load = useCallback(async () => {
    if (!session || !guestToken) return;
    setLoading(true);
    setError(null);
    try {
      const existing = await fetchCurrentPlan(session.session_id, guestToken);
      setBundle(existing);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load application plan.");
    } finally {
      setLoading(false);
    }
  }, [session, guestToken]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleGenerate = async (regenerate = false) => {
    if (!session || !guestToken) return;
    setLoading(true);
    setError(null);
    try {
      const next = await generatePlan(session.session_id, guestToken, { regenerate });
      setBundle(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate plan.");
    } finally {
      setLoading(false);
    }
  };

  const handleTaskStatus = async (taskId: string, status: TaskDisplayStatus) => {
    if (!session || !guestToken) return;
    setError(null);
    try {
      const updated = await updatePlanTask(session.session_id, guestToken, taskId, status);
      setBundle(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update task.");
    }
  };

  const handleShareHelper = async () => {
    if (!session || !guestToken) return;
    try {
      const summary = await fetchHelperShareSummary(session.session_id, guestToken);
      setShareSummary(summary);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not build helper checklist.");
    }
  };

  const handleListen = async () => {
    if (!bundle || !session || !guestToken) return;
    if (playing && audioRef.current) {
      audioRef.current.pause();
      setPlaying(false);
      return;
    }
    const text = `${resolveMap(bundle.target_title, locale, bundle.target_id)}. ${bundle.tasks
      .map((tk) => `Step ${tk.step_number}: ${resolveMap(tk.title, locale, tk.task_id)}.`)
      .join(" ")}`;
    try {
      const synth = await synthesizeSpeech(session.session_id, guestToken, text, {
        languageCode: locale,
        outputAudioCodec: "mp3",
      });
      const audio = new Audio(`data:${synth.mime_type};base64,${synth.audio_base64}`);
      audioRef.current = audio;
      setPlaying(true);
      audio.onended = () => setPlaying(false);
      await audio.play();
    } catch {
      setPlaying(false);
    }
  };

  if (!session) {
    return (
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-6">
        <h1 className="text-xl font-bold text-[#1B365D]">{t("stages.applyTitle")}</h1>
        <p className="mt-2 text-sm text-[#475569]">{t("stages.applyDesc")}</p>
        <Link
          to="/"
          className="mt-4 inline-flex min-h-[44px] items-center rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white"
        >
          {t("nav.need")}
        </Link>
      </section>
    );
  }

  const completedCount = bundle?.tasks.filter((tk) => tk.status === "COMPLETED").length ?? 0;
  const totalCount = bundle?.tasks.length ?? 0;

  return (
    <div className="flex flex-col gap-5">
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 sm:p-6">
        <h1 className="text-xl font-bold text-[#1B365D] sm:text-2xl">
          {t("stages.applyTitle")}
        </h1>
        <p className="mt-1 text-xs text-[#475569]">
          {bundle?.disclaimer ??
            "JANSETU AI prepares your action plan only. Official submission occurs solely on government portals."}
        </p>

        {error && (
          <div
            role="alert"
            className="mt-3 rounded-xl border border-[#B91C1C]/30 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-[#B91C1C]"
          >
            {error}
          </div>
        )}

        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            disabled={loading}
            onClick={() => void handleGenerate(Boolean(bundle))}
            className="min-h-[44px] cursor-pointer rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white hover:bg-[#054673]"
          >
            {bundle ? "Regenerate Plan" : "Generate Action Plan"}
          </button>
          {bundle && (
            <>
              <button
                type="button"
                onClick={() => void handleListen()}
                className="min-h-[44px] cursor-pointer rounded-xl border border-[#0D6862]/30 bg-white px-4 text-xs font-semibold text-[#0D6862]"
              >
                {playing ? t("needIntake.stopAudio") : t("needIntake.playAudio")}
              </button>
              <button
                type="button"
                onClick={() => void handleShareHelper()}
                className="min-h-[44px] cursor-pointer rounded-xl border border-[#CAD9E4] bg-white px-4 text-xs font-semibold text-[#1B365D]"
              >
                Share Checklist for Helper
              </button>
            </>
          )}
        </div>

        {bundle && (
          <div className="mt-5 flex flex-col gap-4">
            <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-bold text-[#1B365D]">
                  {resolveMap(bundle.target_title, locale, bundle.target_id)} (Rev{" "}
                  {bundle.plan.revision})
                </h2>
                <span className="text-xs font-semibold text-[#0D6862]">
                  {completedCount} / {totalCount} steps completed
                </span>
              </div>

              {bundle.ready_for_submission ? (
                <p className="mt-2 rounded-lg bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">
                  Pre-submission readiness checks passed. Proceed to the official portal link below.
                </p>
              ) : (
                <div className="mt-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                  <strong>Not Ready for Submission:</strong>
                  <ul className="mt-1 list-disc pl-4">
                    {bundle.readiness_blockers.map((blk, i) => (
                      <li key={i}>{blk}</li>
                    ))}
                  </ul>
                  <Link to="/documents" className="mt-1 inline-block font-semibold underline">
                    Review Documents & Prerequisites
                  </Link>
                </div>
              )}
            </div>

            <ol className="flex flex-col gap-3">
              {bundle.tasks.map((task) => (
                <li
                  key={task.task_id}
                  className="rounded-xl border border-[#CAD9E4] bg-white p-4 text-sm text-[#1B365D]"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold">
                      Step {task.step_number}: {resolveMap(task.title, locale, task.task_id)}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-[#475569]">
                      {task.status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-[#475569]">{task.status_reason}</p>
                  <div className="mt-2.5 flex flex-wrap items-center gap-2">
                    {task.portal_url && (
                      <a
                        href={task.portal_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex min-h-[36px] items-center rounded-lg border border-[#075A92]/30 bg-[#F5F9FC] px-3 text-xs font-semibold text-[#075A92] underline"
                      >
                        Open Official Portal ↗
                      </a>
                    )}
                    {task.status !== "COMPLETED" && task.status !== "BLOCKED" && (
                      <button
                        type="button"
                        onClick={() => void handleTaskStatus(task.task_id, "COMPLETED")}
                        className="min-h-[36px] cursor-pointer rounded-lg bg-[#0D6862] px-3 text-xs font-semibold text-white"
                      >
                        Mark Completed
                      </button>
                    )}
                  </div>
                </li>
              ))}
            </ol>

            {shareSummary && (
              <div className="rounded-xl border border-[#0D6862]/30 bg-white p-4 text-xs text-[#1B365D]">
                <h3 className="font-bold">Non-Sensitive Helper Checklist</h3>
                <p className="mt-1 text-[#475569]">{shareSummary.disclaimer}</p>
                <ul className="mt-2 list-disc pl-5">
                  {shareSummary.checklist_items.map((it) => (
                    <li key={it.step}>
                      Step {it.step}: {it.title} ({it.status})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
