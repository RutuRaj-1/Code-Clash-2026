import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  fetchCurrentPlan,
  recordFollowUpStatus,
  type PlanBundleResponse,
} from "../api/plans";
import { useSession } from "../state/SessionContext";

export function FollowUpPage() {
  const { t } = useTranslation();
  const { session, guestToken } = useSession();

  const [bundle, setBundle] = useState<PlanBundleResponse | null>(null);
  const [statusVal, setStatusVal] = useState("SUBMISSION_REPORTED");
  const [refNumber, setRefNumber] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    if (!session || !guestToken) return;
    try {
      const res = await fetchCurrentPlan(session.session_id, guestToken);
      setBundle(res);
    } catch {
      // ignore if no plan yet
    }
  }, [session, guestToken]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRecord = async (e: FormEvent) => {
    e.preventDefault();
    if (!session || !guestToken) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await recordFollowUpStatus(
        session.session_id,
        guestToken,
        statusVal,
        refNumber
      );
      setBundle(updated);
      setRefNumber("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not record follow-up update.");
    } finally {
      setSaving(false);
    }
  };

  if (!session) {
    return (
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-6">
        <h1 className="text-xl font-bold text-[#1B365D]">{t("stages.followUpTitle")}</h1>
        <p className="mt-2 text-sm text-[#475569]">{t("stages.followUpDesc")}</p>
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
          {t("stages.followUpTitle")}
        </h1>
        <p className="mt-1 text-xs text-[#475569]">
          Statuses recorded here are <strong>citizen self-reported</strong> for personal tracking
          and are not synchronized with official government portals.
        </p>

        {error && (
          <div
            role="alert"
            className="mt-3 rounded-xl border border-[#B91C1C]/30 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-[#B91C1C]"
          >
            {error}
          </div>
        )}

        {!bundle ? (
          <div className="mt-4 rounded-xl border border-[#CAD9E4] bg-white p-4 text-sm text-[#475569]">
            Generate an action plan in{" "}
            <Link to="/apply" className="font-semibold text-[#075A92] underline">
              {t("nav.apply")}
            </Link>{" "}
            before recording submission follow-up.
          </div>
        ) : (
          <div className="mt-4 flex flex-col gap-4">
            <form
              onSubmit={(e) => void handleRecord(e)}
              className="flex flex-col gap-3 rounded-xl border border-[#CAD9E4] bg-white p-4"
            >
              <label className="flex flex-col gap-1 text-xs font-semibold text-[#1B365D]">
                <span>Self-Reported Status</span>
                <select
                  value={statusVal}
                  onChange={(e) => setStatusVal(e.target.value)}
                  className="min-h-[44px] rounded-xl border border-[#CAD9E4] px-3 text-sm"
                >
                  <option value="HANDED_OFF">Opened Official Portal</option>
                  <option value="SUBMISSION_REPORTED">Submitted Application (Self-Reported)</option>
                  <option value="CORRECTION_REPORTED">Correction Requested</option>
                  <option value="OUTCOME_REPORTED">Outcome Received (Self-Reported)</option>
                </select>
              </label>

              <label className="flex flex-col gap-1 text-xs font-semibold text-[#1B365D]">
                <span>Acknowledgement Reference (stored masked to last 4 digits)</span>
                <input
                  type="text"
                  value={refNumber}
                  onChange={(e) => setRefNumber(e.target.value)}
                  placeholder="Optional reference number"
                  className="min-h-[44px] rounded-xl border border-[#CAD9E4] px-3 text-sm"
                />
              </label>

              <button
                type="submit"
                disabled={saving}
                className="min-h-[44px] self-start cursor-pointer rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white hover:bg-[#054673]"
              >
                Save Self-Reported Update
              </button>
            </form>

            {bundle.status_events.length > 0 && (
              <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
                <h2 className="text-sm font-bold text-[#1B365D]">Follow-Up History</h2>
                <ul className="mt-2 flex flex-col gap-2 text-xs text-[#475569]">
                  {bundle.status_events.map((evt) => (
                    <li key={evt.event_id} className="rounded-lg bg-[#F5F9FC] p-2.5">
                      <strong className="text-[#1B365D]">{evt.status}</strong> ·{" "}
                      <span>{evt.provenance}</span>
                      {evt.masked_reference_number && (
                        <span> · Ref: {evt.masked_reference_number}</span>
                      )}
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
