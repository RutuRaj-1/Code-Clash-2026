import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import {
  fetchSchemeDetail,
  selectSchemeInSession,
  type SchemeDetailResponse,
} from "../api/shortlist";
import { synthesizeSpeech } from "../api/speech";
import { useSession } from "../state/SessionContext";

function resolveMap(map: Record<string, string>, locale: string, fallback = ""): string {
  return map[locale] || map["en-IN"] || Object.values(map)[0] || fallback;
}

export function SchemeDetailPage() {
  const { schemeId = "" } = useParams<{ schemeId: string }>();
  const { t } = useTranslation();
  const { session, guestToken, locale } = useSession();

  const [detail, setDetail] = useState<SchemeDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedNotice, setSelectedNotice] = useState<string | null>(null);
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

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetchSchemeDetail(schemeId, session?.session_id, guestToken)
      .then((res) => {
        if (active) setDetail(res);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load scheme");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [schemeId, session?.session_id, guestToken]);

  const handleListen = async () => {
    if (!detail || !session || !guestToken) return;
    if (playing && audioRef.current) {
      audioRef.current.pause();
      setPlaying(false);
      return;
    }
    const text = `${resolveMap(detail.title, locale, detail.canonical_slug)}. ${resolveMap(
      detail.short_description,
      locale,
      ""
    )}`;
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

  const handleSelect = async () => {
    if (!session || !guestToken || !detail) return;
    try {
      await selectSchemeInSession(session.session_id, guestToken, detail.scheme_id);
      setSelectedNotice(`Saved "${resolveMap(detail.title, locale, detail.scheme_id)}" to your session.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to select scheme.");
    }
  };

  if (loading) {
    return <p className="text-sm text-[#475569]">{t("discovery.loading")}</p>;
  }
  if (error || !detail) {
    return (
      <div role="alert" className="rounded-xl border border-[#B91C1C]/30 bg-red-50 p-4 text-sm text-[#B91C1C]">
        {error ?? "Published scheme not found."}
      </div>
    );
  }

  const benefitAmount = detail.benefit?.amount_inr;
  const benefitStatus = String(detail.benefit?.amount_status ?? "unknown");

  return (
    <div className="flex flex-col gap-5">
      <section className="rounded-2xl border border-[#CAD9E4] bg-[#F5F9FC] p-4 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="rounded-full border border-[#0D6862]/25 bg-white px-2.5 py-0.5 text-xs font-semibold text-[#0D6862]">
            {detail.lifecycle_status} · {detail.active_version_id}
          </span>
          {detail.is_discovery_only && (
            <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              Discovery Only (No Workflow Rules)
            </span>
          )}
        </div>

        <h1 className="mt-2 text-xl font-bold text-[#1B365D] sm:text-2xl">
          {resolveMap(detail.title, locale, detail.canonical_slug)}
        </h1>
        <p className="mt-2 text-sm text-[#475569]">
          {resolveMap(detail.short_description, locale, "Description pending verification.")}
        </p>

        <div className="mt-4 flex flex-wrap gap-2">
          {session && guestToken && (
            <>
              <button
                type="button"
                onClick={() => void handleSelect()}
                className="min-h-[44px] cursor-pointer rounded-xl bg-[#075A92] px-4 text-sm font-semibold text-white hover:bg-[#054673]"
              >
                Select This Scheme
              </button>
              <button
                type="button"
                onClick={() => void handleListen()}
                className="min-h-[44px] cursor-pointer rounded-xl border border-[#0D6862]/30 bg-white px-4 text-xs font-semibold text-[#0D6862]"
              >
                {playing ? t("needIntake.stopAudio") : t("needIntake.playAudio")}
              </button>
            </>
          )}
          <Link
            to="/schemes"
            className="inline-flex min-h-[44px] items-center rounded-xl border border-[#CAD9E4] bg-white px-4 text-xs font-semibold text-[#1B365D]"
          >
            Back to Schemes
          </Link>
        </div>

        {selectedNotice && (
          <p className="mt-3 rounded-xl border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">
            {selectedNotice}
          </p>
        )}

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Verified Benefit</h2>
            <p className="mt-1 text-sm text-[#475569]">
              {benefitAmount !== undefined && benefitAmount !== null
                ? `INR ${String(benefitAmount)} (${benefitStatus})`
                : `Benefit details: ${benefitStatus} (not yet confirmed in published record)`}
            </p>
          </div>
          <div className="rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Application Channels</h2>
            <p className="mt-1 text-sm text-[#475569]">
              {detail.application_channels.length > 0
                ? detail.application_channels.join(", ")
                : "Not specified in published record"}
            </p>
          </div>
        </div>

        {detail.linked_services.length > 0 && (
          <div className="mt-4 rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Linked Prerequisite Services</h2>
            <ul className="mt-2 flex flex-col gap-2">
              {detail.linked_services.map((svc) => (
                <li key={svc.service_id}>
                  <Link
                    to={`/services/${svc.service_id}`}
                    className="text-sm font-semibold text-[#075A92] underline"
                  >
                    {resolveMap(svc.title, locale, svc.canonical_slug)}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        )}

        {detail.sources.length > 0 && (
          <div className="mt-4 rounded-xl border border-[#CAD9E4] bg-white p-4">
            <h2 className="text-sm font-bold text-[#1B365D]">Official Source Evidence</h2>
            <ul className="mt-2 flex flex-col gap-1.5 text-xs text-[#475569]">
              {detail.sources.map((src) => (
                <li key={src.source_id}>
                  <span className="font-semibold text-[#1B365D]">{src.authority || src.source_id}</span>{" "}
                  ({src.verification_status})
                  {src.official_url && (
                    <>
                      {" · "}
                      <a
                        href={src.official_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-semibold text-[#075A92] underline"
                      >
                        {src.official_url} ↗
                      </a>
                    </>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        <p className="mt-4 text-xs text-[#475569]">{detail.disclaimer}</p>
      </section>
    </div>
  );
}
